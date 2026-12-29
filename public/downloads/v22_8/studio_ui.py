# ==============================================================================
# RPA AS/400 STUDIO UI - CLEAN ERGONOMIC WEB APP (PART 1/2)
# Drag-and-Drop | Condition Builder | Safety Gate | Lookup & Table Builder
# Copyright (c) Hendrawan CBS 2026. All Rights Reserved.
# ==============================================================================

HTML_APP = r"""<!DOCTYPE html>
<html lang="id" data-theme="light">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>RPA AS/400 Studio — Hendrawan CBS 2026</title>
<style>
  :root {
    --bg: #0d1117;
    --surface: #131922;
    --panel: #1a2230;
    --panel-hover: #232d3f;
    --border: #293548;
    --border-soft: #212b3b;
    --text: #e6edf3;
    --muted: #9fb0c7;
    --accent: #3b82f6;
    --accent-h: #2563eb;
    --accent-soft: rgba(59,130,246,.15);
    --ok: #10b981;
    --ok-soft: rgba(16,185,129,.15);
    --blue: #3b82f6;
    --purple: #a855f7;
    --amber: #f59e0b;
    --red: #ef4444;
    --cyan: #06b6d4;
    --topbar-bg: #131922;
    --footer-bg: #131922;
    --input-bg: #0d1117;
    --btn-bg: #1a2230;
    --btn-hover: #232d3f;
    --shadow-sm: 0 2px 8px rgba(0,0,0,.28);
    --shadow-lg: 0 18px 42px rgba(0,0,0,.58);
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
    background: var(--bg);
    color: var(--text);
    height: 100vh;
    display: flex;
    flex-direction: column;
    overflow: hidden;
    font-size: 13px;
    line-height: 1.45;
  }
  code { font-family: Consolas, monospace; font-size: 11.5px; color: #93c5fd; }

  .topbar {
    display: flex; align-items: center; justify-content: space-between;
    padding: 8px 16px; background: #0b1120; border-bottom: 1px solid var(--border); gap: 10px;
  }
  .brand { display: flex; align-items: center; gap: 8px; font-weight: 700; font-size: 14.5px; letter-spacing: .2px; }
  .badge {
    font-size: 11px; padding: 2px 8px; border-radius: 99px;
    background: rgba(16,185,129,.14); color: #34d399; border: 1px solid rgba(16,185,129,.35);
    font-weight: 600; white-space: nowrap;
  }
  .badge.warn { background: rgba(245,158,11,.14); color: #fbbf24; border-color: rgba(245,158,11,.35); }
  .tabs { display: flex; gap: 5px; }
  .tab-btn {
    background: transparent; border: 1px solid transparent; color: var(--muted);
    padding: 6px 13px; border-radius: 7px; cursor: pointer; font-weight: 600; font-size: 12.5px; transition: .15s;
  }
  .tab-btn:hover { color: var(--text); background: var(--surface); }
  .tab-btn.active { background: var(--panel); color: #fff; border-color: var(--accent); }

  .main { flex: 1; overflow: hidden; display: flex; position: relative; }
  .view { display: none; width: 100%; height: 100%; overflow: hidden; }
  .view.active { display: flex; }
  .app-footer {
    display: flex; align-items: center; justify-content: space-between;
    padding: 5px 16px; background: #080d1a; border-top: 1px solid var(--border); font-size: 11.5px; color: var(--muted);
  }
  .app-footer b { color: var(--text); }

  .card {
    background: var(--panel); border: 1px solid var(--border); border-radius: 9px; padding: 13px;
  }
  .card h3 {
    font-size: 11.5px; text-transform: uppercase; letter-spacing: .55px; color: var(--muted); margin-bottom: 9px;
  }
  label { display: block; font-size: 11.5px; color: var(--muted); margin-bottom: 4px; }
  input[type="date"], input[type="time"] { color-scheme: dark; cursor: pointer; }
  .preset-chips { display: flex; flex-wrap: wrap; gap: 5px; margin-top: 6px; }
  .preset-chip {
    background: #142036; border: 1px solid var(--border); color: #93c5fd;
    padding: 3px 8px; border-radius: 99px; font-size: 11px; font-weight: 600; cursor: pointer; transition: .12s;
  }
  .preset-chip:hover { background: var(--blue); border-color: var(--blue); color: #fff; }
  input[type="text"], input[type="password"], input[type="number"], input[type="time"], input[type="date"], select, textarea {
    width: 100%; background: #0d1526; border: 1px solid var(--border); color: var(--text);
    padding: 6px 9px; border-radius: 6px; font-size: 12.5px; font-family: inherit; transition: border-color .15s;
  }
  input:focus, select:focus, textarea:focus { outline: none; border-color: var(--accent); }
  .err-border { border-color: var(--red) !important; box-shadow: 0 0 0 2px rgba(239,68,68,.25); }
  .warn-border { border-color: var(--amber) !important; }
  .row { display: flex; gap: 8px; align-items: center; }
  .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
  .grid-3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }
  .grid-4 { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; }
  .btn {
    padding: 6px 11px; border-radius: 6px; border: 1px solid var(--border);
    background: #26344a; color: var(--text); cursor: pointer; font-weight: 600; font-size: 12px;
    white-space: nowrap; transition: .14s;
  }
  .btn:hover { background: #334663; }
  .btn:disabled { opacity: .42; cursor: not-allowed; }
  .btn-primary { background: var(--accent); border-color: var(--accent); color: #042814; }
  .btn-primary:hover { background: var(--accent-h); color: #fff; }
  .btn-danger { background: var(--red); border-color: var(--red); color: #fff; }
  .btn-blue { background: var(--blue); border-color: var(--blue); color: #fff; }
  .btn-amber { background: #b45309; border-color: var(--amber); color: #fff; }
  .btn-purple { background: #7e22ce; border-color: var(--purple); color: #fff; }
  .btn-sm { padding: 4px 8px; font-size: 11px; }
  .btn-flt.active { background: var(--blue); border-color: var(--blue); color: #fff; }
  .chk { display: inline-flex; align-items: center; gap: 6px; cursor: pointer; color: var(--text); font-size: 12px; user-select: none; }
  .chk input { width: auto; accent-color: var(--accent); }
  .mt-6 { margin-top: 6px; } .mt-8 { margin-top: 8px; } .mt-10 { margin-top: 10px; } .mt-12 { margin-top: 12px; }
  .hint { font-size: 11px; color: var(--muted); margin-top: 4px; }
  .step-hint { font-size: 11px; color: #7dd3fc; margin-top: 6px; }
  .disabled-area { opacity: .45; pointer-events: none; }
  .pill-box { padding: 9px 10px; border-radius: 7px; background: #0d1526; border: 1px solid var(--border-soft); }

  /* TAB 1: RUNNER */
  .runner-layout { display: grid; grid-template-columns: 450px 1fr; gap: 14px; padding: 14px; width: 100%; height: 100%; }
  .runner-left { display: flex; flex-direction: column; gap: 11px; overflow-y: auto; padding-right: 4px; }
  .runner-right { display: flex; flex-direction: column; gap: 10px; overflow: hidden; }
  .stat-grid { display: grid; grid-template-columns: repeat(5, 1fr); gap: 9px; }
  .stat-box { background: var(--panel); border: 1px solid var(--border); border-radius: 8px; padding: 9px 11px; }
  .stat-box .num { font-size: 19px; font-weight: 700; margin-top: 2px; }
  .progress-wrap { background: #0b1120; height: 10px; border-radius: 99px; overflow: hidden; border: 1px solid var(--border); }
  .progress-bar { height: 100%; width: 0%; background: linear-gradient(90deg, var(--accent), var(--cyan)); transition: width .25s; }
  .log-box {
    flex: 1; background: #070b14; border: 1px solid var(--border); border-radius: 8px;
    padding: 10px; overflow-y: auto; font-family: Consolas, monospace; font-size: 12px; line-height: 1.5; white-space: pre-wrap;
  }
  .log-err { color: #f87171; } .log-warn { color: #fbbf24; } .log-ok { color: #34d399; } .log-info { color: #38bdf8; }
  .queue-item {
    display: flex; justify-content: space-between; align-items: center;
    padding: 6px 9px; background: #0d1526; border: 1px solid var(--border); border-radius: 6px; margin-top: 6px; font-size: 11.5px;
  }

  /* TAB 2: VISUAL DESIGNER */
  .designer-wrap { display: flex; flex-direction: column; width: 100%; height: 100%; }
  .mod-bar {
    display: flex; align-items: center; gap: 7px; padding: 7px 14px;
    background: var(--surface); border-bottom: 1px solid var(--border); flex-wrap: wrap;
  }
  .target-pill {
    font-size: 11px; font-family: Consolas, monospace; color: #93c5fd;
    background: #0d1526; border: 1px solid var(--border); padding: 3px 8px; border-radius: 6px;
  }
  .designer-body { flex: 1; display: flex; overflow: hidden; width: 100%; }
  .sec-sidebar {
    width: 195px; min-width: 130px; max-width: 380px; flex-shrink: 0;
    background: #0b1120; border-right: 1px solid var(--border);
    padding: 10px; overflow-y: auto; display: flex; flex-direction: column; gap: 5px;
  }
  .h-resizer {
    width: 6px; flex-shrink: 0; cursor: col-resize; background: #0d1526;
    border-left: 1px solid var(--border-soft); border-right: 1px solid var(--border-soft);
    display: flex; align-items: center; justify-content: center; transition: background .12s;
    user-select: none; position: relative; z-index: 5;
  }
  .h-resizer::after {
    content: ""; width: 2px; height: 34px; border-radius: 2px; background: #475569;
  }
  .h-resizer:hover, .h-resizer.is-resizing { background: rgba(16,185,129,.25); }
  .h-resizer:hover::after, .h-resizer.is-resizing::after { background: var(--accent); }

  .v-resizer {
    height: 8px; flex-shrink: 0; cursor: row-resize; background: transparent;
    display: flex; align-items: center; justify-content: center; user-select: none;
    margin: -3px 0; border-radius: 4px; transition: background .12s;
  }
  .v-resizer::after {
    content: ""; width: 42px; height: 3px; border-radius: 99px; background: #334155;
  }
  .v-resizer:hover, .v-resizer.is-resizing { background: rgba(16,185,129,.18); }
  .v-resizer:hover::after, .v-resizer.is-resizing::after { background: var(--accent); }

  #right-drawer {
    width: 520px; min-width: 280px; max-width: 80vw; flex-shrink: 0;
    background: #0b1120; display: flex; flex-direction: column; overflow: hidden;
  }
  #pane-picker {
    flex: 1; overflow-y: auto; overflow-x: hidden; padding: 10px;
    display: flex; flex-direction: column; gap: 8px;
  }
  #pane-picker > * { flex-shrink: 0; }
  #screen-grid {
    --cell-font: 11px; --cell-w: 6.8px; --cell-h: 15px;
    background: #050a05; border: 1px solid #14532d; border-radius: 6px; padding: 7px;
    font-family: Consolas, monospace; font-size: var(--cell-font); line-height: 1.25;
    color: #33ff66; overflow: auto; user-select: none;
    height: 360px; min-height: 110px;
  }
  body.is-col-resizing, body.is-col-resizing * { cursor: col-resize !important; user-select: none !important; }
  body.is-row-resizing, body.is-row-resizing * { cursor: row-resize !important; user-select: none !important; }
  .sec-item {
    padding: 7px 10px; border-radius: 6px; cursor: pointer; color: var(--muted);
    font-weight: 600; display: flex; justify-content: space-between; align-items: center; font-size: 12px;
  }
  .sec-item:hover { background: var(--panel); color: var(--text); }
  .sec-item.active { background: rgba(16,185,129,.15); color: var(--accent); border: 1px solid rgba(16,185,129,.38); }

  .canvas-shell { flex: 1; display: flex; flex-direction: column; overflow: hidden; min-width: 0; }
  .canvas-sticky-head {
    flex-shrink: 0; padding: 10px 16px 8px; background: var(--bg);
    border-bottom: 1px solid var(--border-soft); display: flex; flex-direction: column; gap: 8px; z-index: 6;
  }
  .canvas-col { flex: 1; padding: 12px 16px; overflow-y: auto; display: flex; flex-direction: column; gap: 10px; min-height: 0; }

  .step-list-container { display: flex; flex-direction: column; gap: 8px; min-height: 28px; padding-bottom: 6px; }
  .step-card {
    background: var(--panel); border: 1px solid var(--border); border-left: 4px solid var(--blue);
    border-radius: 8px; padding: 10px 12px; transition: border-color .12s, opacity .15s;
  }
  .step-card.cat-input { border-left-color: var(--blue); }
  .step-card.cat-read { border-left-color: var(--amber); }
  .step-card.cat-flow { border-left-color: var(--purple); background: #1a1e34; }
  .step-card.cat-out { border-left-color: var(--accent); }
  .step-card.cat-ui { border-left-color: var(--cyan); }
  .step-card.is-muted {
    opacity: .42; filter: grayscale(.6); border-style: dashed; background: #141c2c;
  }
  .step-active-chk {
    width: 15px !important; height: 15px !important; accent-color: var(--accent);
    cursor: pointer; margin: 0 3px; flex-shrink: 0; vertical-align: middle;
  }
  .step-card.is-muted .step-active-chk { filter: none; }

  .seg-switch {
    display: inline-flex; background: #0b1120; border: 1px solid var(--border);
    border-radius: 7px; padding: 2px; gap: 2px;
  }
  .seg-btn {
    border: none; background: transparent; color: var(--muted);
    padding: 4px 10px; border-radius: 5px; cursor: pointer; font-weight: 600; font-size: 11.5px; transition: .14s;
  }
  .seg-btn:hover { color: #fff; }
  .seg-btn.active { background: var(--accent); color: #042814; }
  .seg-btn.active.is-dbg { background: var(--amber); color: #1c1002; }

  .dd-wrap { position: relative; display: inline-block; }
  .dd-menu {
    display: none; position: absolute; right: 0; top: calc(100% + 5px); min-width: 185px;
    background: #131d31; border: 1px solid var(--border); border-radius: 8px;
    padding: 5px; box-shadow: 0 12px 28px rgba(0,0,0,.55); z-index: 60;
    flex-direction: column; gap: 3px;
  }
  .dd-menu.open { display: flex; }
  .dd-item {
    background: transparent; border: none; color: var(--text); text-align: left;
    padding: 6px 9px; border-radius: 5px; cursor: pointer; font-size: 12px; font-weight: 600;
  }
  .dd-item:hover { background: var(--panel-hover); }
  .dd-item.danger { color: #f87171; }
  .dd-item.danger:hover { background: rgba(239,68,68,.16); }

  /* DEDICATED DEBUG WORKBENCH */
  .dbg-wb {
    flex: 1; display: none; flex-direction: column; overflow: hidden; width: 100%;
  }
  .dbg-wb.active { display: flex; }
  .dbg-wb-toolbar {
    display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap;
    padding: 8px 14px; background: #0e1729; border-bottom: 1px solid var(--border);
  }
  .dbg-wb-split { flex: 1; display: flex; overflow: hidden; min-height: 0; }
  .dbg-wb-left {
    width: 44%; min-width: 0; flex-shrink: 0; display: flex; flex-direction: column; overflow: hidden;
    background: #0b1120;
  }
  .dbg-wb-right {
    flex: 1; min-width: 240px; display: flex; flex-direction: column; overflow: hidden;
    padding: 10px 12px; gap: 8px; background: #0f172a; min-height: 0;
  }
  .dbg-sec-pills {
    display: flex; gap: 5px; flex-wrap: wrap; padding: 8px 10px;
    background: #0d1526; border-bottom: 1px solid var(--border-soft);
  }
  .dbg-sec-pill {
    border: 1px solid var(--border); background: #162032; color: var(--muted);
    padding: 3px 9px; border-radius: 99px; font-size: 11px; font-weight: 600; cursor: pointer;
  }
  .dbg-sec-pill.active { background: rgba(16,185,129,.18); color: #34d399; border-color: var(--accent); }
  .dbg-step-list { flex: 1; overflow-y: auto; padding: 8px 10px; }
  .dbg-row {
    display: flex; align-items: center; gap: 7px; padding: 5px 8px;
    border-radius: 6px; border: 1px solid transparent; border-left: 3px solid var(--blue);
    background: #141f34; margin-bottom: 4px; font-size: 12px; transition: .12s;
  }
  .dbg-row.cat-input { border-left-color: var(--blue); }
  .dbg-row.cat-read { border-left-color: var(--amber); }
  .dbg-row.cat-flow { border-left-color: var(--purple); }
  .dbg-row.cat-out { border-left-color: var(--accent); }
  .dbg-row.cat-ui { border-left-color: var(--cyan); }
  .dbg-row.is-muted { opacity: .40; filter: grayscale(.6); border-style: dashed; }
  .dbg-row.is-bp-hit {
    border-color: #fbbf24 !important; background: #2a2614 !important;
    box-shadow: 0 0 0 1px #fbbf24, 0 0 14px rgba(251,191,36,.32);
  }
  .dbg-row-sum {
    flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
    color: #cbd5e1; font-family: Consolas, monospace; font-size: 11.5px;
  }
  .dbg-row-play { opacity: .35; transition: opacity .12s; }
  .dbg-row:hover .dbg-row-play { opacity: 1; }
  .dbg-branch-lbl {
    font-size: 10.5px; font-weight: 700; color: var(--muted);
    margin: 4px 0 3px 16px; letter-spacing: .3px;
  }
  .dbg-screen-box {
    --wb-font: 12px;
    background: #050a05; border: 1px solid #14532d; border-radius: 7px; padding: 9px 11px;
    font-family: Consolas, monospace; font-size: var(--wb-font); line-height: 1.32; color: #33ff66;
    overflow: auto; white-space: pre; height: 340px; min-height: 90px; flex-shrink: 0;
  }
  .dbg-screen-box.is-full-height { flex: 1 !important; height: auto !important; }
  .dbg-bottom-wrap {
    flex: 1; min-height: 0; display: flex; flex-direction: column; gap: 6px; overflow: hidden;
  }
  .dbg-var-changed { background: rgba(16,185,129,.16); color: #6ee7b7 !important; font-weight: 700; }

  /* MONITORING SUB-TABS */
  .subtab-bar {
    display: flex; gap: 6px; border-bottom: 1px solid var(--border); padding-bottom: 8px; flex-wrap: wrap;
  }
  .subtab-btn {
    border: 1px solid var(--border); background: var(--surface); color: var(--muted);
    padding: 7px 14px; border-radius: 7px; cursor: pointer; font-weight: 600; font-size: 12px; transition: .14s;
  }
  .subtab-btn:hover { color: #fff; background: var(--panel); }
  .subtab-btn.active { background: rgba(16,185,129,.16); color: #34d399; border-color: var(--accent); }
  .mon-subpane { display: none; flex: 1; min-height: 0; }
  .mon-subpane.active { display: flex; flex-direction: column; gap: 12px; }
  .mj-row-card {
    background: #0d1526; border: 1px solid var(--border); border-radius: 8px; padding: 10px 12px;
    display: flex; flex-direction: column; gap: 7px; margin-top: 8px;
  }
  .step-card.is-dragging { opacity: .35; }
  .step-card.drop-top { border-top: 3px solid var(--accent); }
  .step-card.drop-bot { border-bottom: 3px solid var(--accent); }
  .step-card.step-hit { box-shadow: 0 0 0 1px var(--amber); }

  .step-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
  .step-head-left { display: flex; align-items: center; gap: 7px; min-width: 0; }
  .drag-handle {
    cursor: grab; color: var(--muted); font-size: 13px; padding: 2px 5px;
    border-radius: 4px; user-select: none; line-height: 1;
  }
  .drag-handle:hover { color: #fff; background: rgba(255,255,255,.1); }
  .drag-handle:active { cursor: grabbing; }
  .step-tag {
    font-size: 11.5px; font-weight: 700; padding: 2px 8px; border-radius: 4px;
    background: #0d1526; color: #fff; font-family: Consolas, monospace;
    white-space: nowrap; flex-shrink: 0;
  }
  .collapse-summary { font-size: 11.5px; color: var(--muted); font-family: Consolas, monospace; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

  .step-actions { display: flex; gap: 4px; align-items: center; }
  .step-actions .sec-btn { opacity: .48; transition: opacity .15s; }
  .step-card:hover .step-actions .sec-btn { opacity: 1; }
  .sec-btn.muted-on { opacity: 1 !important; background: #92400e; border-color: var(--amber); color: #fef3c7; }

  .step-body { margin-top: 9px; }
  .step-card.is-collapsed .step-body,
  .step-card.is-collapsed .nested-box,
  .step-card.is-collapsed .sub-builder-box { display: none; }

  .nested-box {
    margin-top: 9px; padding: 9px 10px 10px 12px; border-left: 2px dashed #475569;
    background: rgba(11, 17, 32, .55); border-radius: 0 7px 7px 0; transition: .12s;
  }
  .nested-box.drop-zone-over, .nested-box.picker-target {
    border-left: 3px solid var(--accent); background: rgba(16,185,129,.09);
    box-shadow: inset 0 0 0 1px rgba(16,185,129,.32);
  }
  .nested-label {
    font-size: 11px; font-weight: 700; color: var(--muted); margin-bottom: 7px;
    display: flex; justify-content: space-between; align-items: center; gap: 6px;
  }

  .sub-builder-box {
    margin-top: 8px; padding: 9px 10px; background: #0d1526;
    border: 1px solid var(--border-soft); border-radius: 7px;
  }
  .sub-builder-head {
    display: flex; justify-content: space-between; align-items: center;
    margin-bottom: 7px; gap: 6px; flex-wrap: wrap;
  }
  .sub-builder-title { font-size: 11px; font-weight: 700; color: #cbd5e1; letter-spacing: .3px; }
  .cond-row {
    display: flex; gap: 6px; align-items: center; flex-wrap: wrap;
    padding: 6px 8px; background: #142036; border: 1px solid #293b59; border-radius: 6px; margin-top: 6px;
  }
  .cond-group {
    margin-top: 7px; padding: 8px 9px; background: rgba(30, 41, 59, .55);
    border: 1px solid #475569; border-left: 3px solid var(--purple); border-radius: 7px;
  }
  .table-card {
    background: var(--panel); border: 1px solid var(--border); border-left: 4px solid var(--cyan);
    border-radius: 9px; padding: 12px; margin-bottom: 10px;
  }
  .excel-lock-banner {
    padding: 10px 12px; border-radius: 8px; margin-bottom: 8px;
    background: rgba(239,68,68,.2); border: 1px solid var(--red); color: #fecaca;
    font-size: 12.5px; font-weight: 600;
  }

  .sec-btn.guard-linked { opacity: 1 !important; border-color: var(--accent); color: #34d399; background: rgba(16,185,129,.15); }
  .subfill-slot-row {
    display: flex; gap: 6px; align-items: center; flex-wrap: wrap;
    padding: 6px 8px; background: #142036; border: 1px solid #293b59; border-radius: 6px; margin-top: 6px;
  }
  .subfill-slot-row.is-off { opacity: .45; }
  .subfill-slot-row.is-hot { border-color: var(--cyan); box-shadow: 0 0 0 1px rgba(6,182,212,.4); }
  .slot-badge {
    font-family: Consolas, monospace; font-size: 11px; padding: 2px 6px; border-radius: 4px;
    background: #0b1120; border: 1px solid #334155; color: #7dd3fc; white-space: nowrap;
  }
  .s-cell {
    display: inline-block; width: var(--cell-w, 6.8px); height: var(--cell-h, 15px); line-height: calc(var(--cell-h, 15px) - 2px);
    text-align: center; cursor: crosshair; box-sizing: border-box;
    border-bottom: 2px solid transparent;
  }
  .s-cell.f-alpha { border-bottom-color: #34d399; background: rgba(16,185,129,.18); }
  .s-cell.f-num { border-bottom-color: #fbbf24; background: rgba(245,158,11,.20); color: #fde68a; }
  .s-cell.f-pass { border-bottom-color: #f472b6; background: rgba(244,114,182,.20); color: #f9a8d4; }
  .s-cell.f-start { border-left: 1px solid rgba(255,255,255,.32); }
  .s-cell.f-end { border-right: 1px solid rgba(255,255,255,.32); }
  .s-cell.f-cand { border-bottom: 2px solid #22d3ee !important; background: rgba(34,211,238,.32) !important; color: #ecfeff !important; }
  .s-cell.f-hover { outline: 1px solid #22d3ee; background: rgba(34,211,238,.28); }
  .s-cell.f-sel { background: #10b981 !important; color: #000 !important; border-bottom-color: #10b981 !important; }
  .s-cell.f-mark-fill { background: rgba(239,68,68,.42) !important; color: #fff !important; border-top: 2px solid #ff2d2d; border-bottom: 2px solid #ff2d2d !important; }
  .s-cell.f-mark-box { background: rgba(239,68,68,.12) !important; border-top: 2px solid #ff2d2d; border-bottom: 2px solid #ff2d2d !important; }
  .s-cell.f-mark-ul { border-bottom: 3px solid #ff2d2d !important; }
  .s-cell.f-mark-start { border-left: 2px solid #ff2d2d !important; }
  .s-cell.f-mark-end { border-right: 2px solid #ff2d2d !important; }
  .field-list-row {
    padding: 5px 7px; border-bottom: 1px solid var(--border-soft);
    display: flex; justify-content: space-between; align-items: center; gap: 6px; font-size: 11px;
  }
  .field-list-row:hover { background: rgba(34,211,238,.09); }

  .bp-dot {
    width: 14px; height: 14px; border-radius: 50%; border: 2px solid #475569;
    background: transparent; cursor: pointer; flex-shrink: 0; display: inline-block;
    transition: .14s; padding: 0;
  }
  .bp-dot:hover { border-color: #f87171; background: rgba(239,68,68,.25); }
  .bp-dot.on { border-color: #ef4444; background: #ef4444; box-shadow: 0 0 8px rgba(239,68,68,.85); }
  .step-card.has-bp { box-shadow: inset 3px 0 0 #ef4444; }
  .step-card.is-bp-hit {
    border-color: #fbbf24 !important;
    box-shadow: 0 0 0 2px #fbbf24, 0 0 18px rgba(251,191,36,.38) !important;
    background: #232216 !important;
  }
  .mon-layout {
    display: flex; flex-direction: column; gap: 12px; padding: 14px;
    width: 100%; height: 100%; overflow-y: auto;
  }
  .mon-grid-main {
    display: grid; grid-template-columns: 1.15fr 1fr; gap: 12px; align-items: start;
  }
  @media (max-width: 1120px) { .mon-grid-main { grid-template-columns: 1fr; } }
  .job-card {
    background: #0d1526; border: 1px solid var(--border); border-left: 4px solid var(--blue);
    border-radius: 8px; padding: 10px 12px; margin-top: 8px;
  }
  .job-card.st-MONITORING { border-left-color: var(--cyan); }
  .job-card.st-RUNNING { border-left-color: var(--accent); }
  .job-card.st-PAUSED, .job-card.st-DEBUG_BP { border-left-color: var(--amber); }
  .job-card.st-ERROR { border-left-color: var(--red); }
  .job-card.st-DONE { border-left-color: #475569; opacity: .82; }
  .job-card.is-selected { box-shadow: 0 0 0 1px var(--cyan); }
  .mon-telemetry {
    margin-top: 7px; padding: 7px 9px; border-radius: 6px;
    background: rgba(6,182,212,.09); border: 1px solid rgba(6,182,212,.3);
    font-family: Consolas, monospace; font-size: 11.5px; color: #cffafe;
  }
  .badge.cyan { background: rgba(6,182,212,.16); color: #22d3ee; border-color: rgba(6,182,212,.45); }
  .badge.err { background: rgba(239,68,68,.16); color: #f87171; border-color: rgba(239,68,68,.45); }
  .badge.muted { background: rgba(148,163,184,.12); color: #cbd5e1; border-color: rgba(148,163,184,.3); }


  .tab-shell {
    display: flex; flex-direction: column; width: 100%; height: 100%; overflow: hidden;
  }
  .tab-subbar {
    display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap;
    padding: 8px 14px; background: var(--surface); border-bottom: 1px solid var(--border); flex-shrink: 0;
  }
  .run-subpane { display: none; flex: 1; min-height: 0; overflow: hidden; }
  .run-subpane.active { display: flex; flex-direction: column; }
  .run-subpane.scroll-pad { overflow-y: auto; padding: 14px; }
  .asset-subpane { display: none; flex: 1; min-height: 0; overflow-y: auto; padding: 14px; }
  .asset-subpane.active { display: flex; flex-direction: column; gap: 12px; }
  .step-prog-strip {
    margin-top: 6px; padding: 5px 8px; border-radius: 6px;
    background: rgba(59,130,246,.10); border: 1px solid rgba(59,130,246,.28);
    font-family: Consolas, monospace; font-size: 11px; color: #bfdbfe;
    display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap;
  }
  .step-prog-strip .st-lbl { color: #e2e8f0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; max-width: 100%; }

  .dur-picker { display: flex; gap: 5px; align-items: center; }
  .dur-picker input[type="number"] { width: 82px; flex-shrink: 0; }
  .dur-picker select { flex: 1; min-width: 96px; }
  .busy-banner {
    margin-top: 6px; padding: 6px 9px; border-radius: 6px; font-size: 11.5px; font-weight: 600;
    background: rgba(245,158,11,.15); border: 1px solid rgba(245,158,11,.45); color: #fde68a; display: none;
  }
  .term-bar {
    display: flex; align-items: center; justify-content: space-between; gap: 6px; flex-wrap: wrap;
    background: #0d1526; border: 1px solid var(--border); border-radius: 6px; padding: 5px 8px;
  }
  .btn-rec { background: #1e293b; border-color: #475569; color: #f87171; }
  .btn-rec.rec-on {
    background: #dc2626; border-color: #f87171; color: #fff;
    box-shadow: 0 0 10px rgba(239,68,68,.75); animation: recPulse 1.2s infinite;
  }
  @keyframes recPulse { 0%,100% { opacity: 1; } 50% { opacity: .68; } }
  .term-keypad {
    background: #0d1526; border: 1px solid var(--border); border-radius: 6px; padding: 7px 8px;
    display: none; flex-direction: column; gap: 6px;
  }
  .term-keypad.open { display: flex; }
  .term-key-row { display: flex; flex-wrap: wrap; gap: 4px; align-items: center; }
  .kbtn {
    padding: 3px 7px; border-radius: 4px; border: 1px solid #334155; background: #1e293b;
    color: #e2e8f0; cursor: pointer; font-family: Consolas, monospace; font-size: 11px; font-weight: 600;
  }
  .kbtn:hover { background: var(--blue); border-color: var(--blue); color: #fff; }
  .kbtn:disabled { opacity: .4; cursor: not-allowed; }
  .kbtn.k-act { background: #065f46; border-color: var(--accent); color: #ecfdf5; }
  .kbtn.k-warn { background: #7c2d12; border-color: var(--amber); color: #fef3c7; }
  #screen-grid.ctrl-mode { border-color: var(--cyan); box-shadow: 0 0 0 1px rgba(6,182,212,.45); outline: none; }
  #screen-grid.ctrl-mode:focus { border-color: var(--accent); box-shadow: 0 0 0 2px rgba(16,185,129,.45); }
  .s-cell.f-cursor {
    background: #ffffff !important; color: #000000 !important;
    outline: 1px solid #38bdf8;
  }
  /* 5250 authentic color codes */
  .s-cell.c-g { color: #00e041; }
  .s-cell.c-w { color: #f2f2f2; }
  .s-cell.c-r { color: #ff4545; }
  .s-cell.c-c { color: #00e6f2; }
  .s-cell.c-y { color: #fff24b; }
  .s-cell.c-p { color: #ff73f5; }
  .s-cell.c-b { color: #5f96ff; }
  .s-cell.c-h { color: transparent !important; text-shadow: none; }
  .s-cell.c-G { background: #00c83c; color: #000 !important; }
  .s-cell.c-W { background: #e8e8e8; color: #000 !important; }
  .s-cell.c-R { background: #dc2626; color: #000 !important; }
  .s-cell.c-C { background: #06b6d4; color: #000 !important; }
  .s-cell.c-Y { background: #eab308; color: #000 !important; }
  .s-cell.c-P { background: #ec4899; color: #000 !important; }
  .s-cell.c-B { background: #3b82f6; color: #000 !important; }

  #right-drawer.picker-fullscreen {
    position: fixed !important; inset: 12px !important; width: auto !important;
    max-width: none !important; z-index: 95; border: 2px solid var(--accent);
    border-radius: 10px; box-shadow: 0 24px 60px rgba(0,0,0,.85);
  }
  #right-drawer.picker-fullscreen #screen-grid { height: 56vh !important; }

  /* Floating Variable Autocomplete Popup */
  .var-ac-menu {
    position: fixed; display: none; z-index: 220; min-width: 240px; max-width: 340px;
    max-height: 230px; overflow-y: auto; background: #0f172a; border: 1px solid var(--accent);
    border-radius: 7px; box-shadow: 0 12px 30px rgba(0,0,0,.7); padding: 4px;
    font-family: Consolas, monospace; font-size: 11.5px;
  }
  .var-ac-item {
    display: flex; align-items: center; justify-content: space-between; gap: 8px;
    padding: 5px 8px; border-radius: 5px; cursor: pointer; color: #e2e8f0;
  }
  .var-ac-item:hover, .var-ac-item.active { background: #1e3a5f; color: #fff; }
  .var-ac-tag {
    font-size: 9.5px; padding: 1px 5px; border-radius: 4px; font-weight: 700;
    background: #1e293b; color: #94a3b8;
  }
  .var-ac-tag.t-excel { background: rgba(16,185,129,.2); color: #34d399; }
  .var-ac-tag.t-var { background: rgba(59,130,246,.22); color: #93c5fd; }
  .var-ac-tag.t-table { background: rgba(245,158,11,.22); color: #fde68a; }
  .var-ac-tag.t-builtin { background: rgba(168,85,247,.22); color: #d8b4fe; }
  .sf-cell { display: inline-block; width: 7.2px; text-align: center; cursor: crosshair; }
  .sf-cell.sf-sel { background: #10b981 !important; color: #000 !important; }
  .sf-cell.sf-col { background: rgba(59,130,246,.32); border-bottom: 2px solid #60a5fa; }
  .sf-row-in { background: rgba(16,185,129,.08); }

  /* ==================== v17.0 MODERN UX / UI REVAMP ==================== */
  ::-webkit-scrollbar { width: 8px; height: 8px; }
  ::-webkit-scrollbar-track { background: transparent; }
  ::-webkit-scrollbar-thumb { background: rgba(148,163,184,.28); border-radius: 99px; }
  ::-webkit-scrollbar-thumb:hover { background: rgba(148,163,184,.48); }

  .card { box-shadow: var(--shadow-sm); }
  .step-card {
    box-shadow: var(--shadow-sm);
    transition: border-color .14s, box-shadow .14s, transform .12s, opacity .15s;
  }
  .step-card:hover { border-color: rgba(148,163,184,.55); box-shadow: 0 4px 14px rgba(0,0,0,.28); }
  .step-card.cat-input { border-left-color: #10b981; }
  .step-card.cat-read { border-left-color: #3b82f6; }
  .step-card.cat-flow { border-left-color: #a855f7; }
  .step-card.cat-out { border-left-color: #f43f5e; }
  .step-card.cat-ui { border-left-color: #06b6d4; }
  .step-num-pill {
    display: inline-flex; align-items: center; justify-content: center;
    min-width: 22px; height: 19px; padding: 0 6px; border-radius: 99px;
    font-size: 10.5px; font-weight: 700; font-family: Consolas, monospace;
    background: rgba(148,163,184,.16); color: var(--text); flex-shrink: 0;
  }
  .step-card.cat-input .step-num-pill { background: rgba(16,185,129,.18); color: #34d399; }
  .step-card.cat-read .step-num-pill { background: rgba(59,130,246,.2); color: #60a5fa; }
  .step-card.cat-flow .step-num-pill { background: rgba(168,85,247,.2); color: #c084fc; }
  .step-card.cat-out .step-num-pill { background: rgba(244,63,94,.2); color: #fb7185; }
  .step-card.cat-ui .step-num-pill { background: rgba(6,182,212,.2); color: #22d3ee; }

  .sec-cnt {
    font-size: 10px; font-weight: 700; font-family: Consolas, monospace;
    padding: 1px 6px; border-radius: 99px; background: rgba(148,163,184,.15); color: var(--muted);
    min-width: 20px; text-align: center;
  }
  .sec-item.active .sec-cnt { background: rgba(16,185,129,.22); color: var(--accent); }

  /* Collapsible Advanced Options Accordion (Tab 1 Run) */
  details.adv-accordion {
    margin-top: 8px; border: 1px solid var(--border-soft); border-radius: 7px;
    background: var(--input-bg); overflow: hidden;
  }
  details.adv-accordion > summary {
    padding: 7px 10px; cursor: pointer; font-size: 11.5px; font-weight: 600;
    color: var(--muted); list-style: none; display: flex; align-items: center; justify-content: space-between;
    user-select: none; transition: color .12s, background .12s;
  }
  details.adv-accordion > summary::-webkit-details-marker { display: none; }
  details.adv-accordion > summary:hover { color: var(--text); background: rgba(148,163,184,.06); }
  details.adv-accordion > summary::after { content: "▾"; font-size: 11px; transition: transform .15s; }
  details.adv-accordion[open] > summary::after { transform: rotate(180deg); }
  details.adv-accordion[open] > summary { border-bottom: 1px solid var(--border-soft); color: var(--text); }
  .adv-accordion-body { padding: 9px 10px; }

  /* Live Step Target Highlight on 5250 Screen Picker */
  .s-cell.f-step-preview {
    background: rgba(251, 191, 36, .34) !important;
    outline: 1px solid #fbbf24;
    color: #fef08a !important;
  }

  /* Screen Picker Direction Selector & Floating Quick Action Bar */
  .picker-dir-bar {
    display: flex; align-items: center; justify-content: space-between; gap: 6px; flex-wrap: wrap;
    background: var(--surface); border: 1px solid var(--border); border-radius: 7px; padding: 5px 8px;
  }
  .picker-float-bar {
    display: none; align-items: center; gap: 5px; flex-wrap: wrap;
    background: linear-gradient(135deg, rgba(16,185,129,.16), rgba(59,130,246,.14));
    border: 1px solid var(--accent); border-radius: 8px; padding: 6px 8px;
    box-shadow: 0 6px 18px rgba(0,0,0,.32);
  }
  .picker-float-bar.open { display: flex; }
  .picker-float-tag {
    font-size: 10.5px; font-weight: 700; color: var(--accent); text-transform: uppercase;
    letter-spacing: .35px; margin-right: 2px;
  }

  /* Tabbed Screen Picker Action Panel */
  .picker-act-tabs {
    display: flex; gap: 4px; margin-top: 7px; border-bottom: 1px solid var(--border-soft); padding-bottom: 6px;
  }
  .picker-act-tab {
    flex: 1; padding: 4px 7px; border-radius: 6px; border: 1px solid transparent;
    background: transparent; color: var(--muted); font-size: 11px; font-weight: 700;
    cursor: pointer; transition: .13s; text-align: center;
  }
  .picker-act-tab:hover { color: var(--text); background: rgba(148,163,184,.1); }
  .picker-act-tab.active { background: rgba(16,185,129,.16); color: var(--accent); border-color: rgba(16,185,129,.42); }
  .picker-act-pane { display: none; margin-top: 7px; }
  .picker-act-pane.active { display: block; }

  /* Quick Command Palette (Ctrl+K) — Full-Feature Universal Search */
  #cmdk-modal {
    position: fixed; inset: 0; background: rgba(2,6,23,.72); backdrop-filter: blur(3px);
    display: none; align-items: flex-start; justify-content: center; padding-top: 7vh; z-index: 250;
  }
  .cmdk-box {
    width: 680px; max-width: 95vw; background: var(--panel); border: 1px solid var(--accent);
    border-radius: 12px; box-shadow: var(--shadow-lg); overflow: hidden;
  }
  .cmdk-head {
    display: flex; align-items: center; gap: 8px; padding: 10px 14px;
    border-bottom: 1px solid var(--border); background: var(--surface);
  }
  .cmdk-head input {
    border: none !important; background: transparent !important; font-size: 14px; padding: 4px 2px;
  }
  .cmdk-cats {
    display: flex; align-items: center; gap: 5px; padding: 7px 12px; flex-wrap: wrap;
    border-bottom: 1px solid var(--border-soft); background: var(--panel);
  }
  .cmdk-cat-btn {
    border: 1px solid var(--border); background: var(--surface); color: var(--muted);
    font-size: 11px; font-weight: 600; padding: 3px 9px; border-radius: 99px; cursor: pointer;
    transition: all .12s;
  }
  .cmdk-cat-btn:hover { color: var(--text); border-color: var(--accent); }
  .cmdk-cat-btn.active { background: var(--accent); color: #fff; border-color: var(--accent); }
  .cmdk-list { max-height: 56vh; overflow-y: auto; padding: 6px 8px; }
  .cmdk-group-hdr {
    font-size: 10px; font-weight: 800; letter-spacing: .6px; text-transform: uppercase;
    color: var(--muted); padding: 7px 8px 3px;
  }
  .cmdk-item {
    display: flex; align-items: center; justify-content: space-between; gap: 10px;
    padding: 7px 10px; border-radius: 7px; cursor: pointer; transition: background .1s;
  }
  .cmdk-item:hover, .cmdk-item.active { background: rgba(16,185,129,.16); }
  .cmdk-item-title { font-weight: 700; font-size: 12.5px; color: var(--text); }
  .cmdk-item-desc { font-size: 11px; color: var(--muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 500px; }
  .cmdk-kbd {
    font-size: 10px; font-family: Consolas, monospace; padding: 2px 6px; border-radius: 5px;
    border: 1px solid var(--border); color: var(--muted); background: var(--input-bg); white-space: nowrap; flex-shrink: 0;
  }
  .cmdk-foot {
    display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap;
    padding: 6px 12px; border-top: 1px solid var(--border-soft); background: var(--surface);
    font-size: 10.5px; color: var(--muted);
  }
  @keyframes recCardPulse {
    0% { box-shadow: 0 0 0 0 rgba(59,130,246,.65); border-color: var(--accent); }
    60% { box-shadow: 0 0 0 4px rgba(59,130,246,.22); border-color: var(--accent); }
    100% { box-shadow: none; }
  }
  .step-rec-flash, .setting-jump-flash {
    animation: recCardPulse 1.1s ease-out;
    border-color: var(--accent) !important;
  }

  /* ==================== LIGHT THEME (1-CLICK TOGGLE) ==================== */
  [data-theme="light"] {
    --bg: #f1f5f9;
    --surface: #ffffff;
    --panel: #ffffff;
    --panel-hover: #f8fafc;
    --border: #cbd5e1;
    --border-soft: #e2e8f0;
    --text: #0f172a;
    --muted: #475569;
    --accent: #059669;
    --accent-h: #047857;
    --topbar-bg: #ffffff;
    --footer-bg: #f8fafc;
    --input-bg: #f8fafc;
    --btn-bg: #e2e8f0;
    --btn-hover: #cbd5e1;
    --shadow-sm: 0 2px 6px rgba(15,23,42,.06);
    --shadow-lg: 0 18px 42px rgba(15,23,42,.18);
  }
  [data-theme="light"] .topbar { background: var(--topbar-bg); border-bottom-color: var(--border); }
  [data-theme="light"] .app-footer { background: var(--footer-bg); }
  [data-theme="light"] .tab-btn.active { background: #ecfdf5; color: #065f46; border-color: var(--accent); }
  [data-theme="light"] input[type="text"],
  [data-theme="light"] input[type="password"],
  [data-theme="light"] input[type="number"],
  [data-theme="light"] input[type="time"],
  [data-theme="light"] input[type="date"],
  [data-theme="light"] select,
  [data-theme="light"] textarea {
    background: var(--input-bg); color: var(--text); border-color: var(--border);
  }
  [data-theme="light"] input[type="date"], [data-theme="light"] input[type="time"] { color-scheme: light; }
  [data-theme="light"] .btn { background: var(--btn-bg); color: var(--text); border-color: var(--border); }
  [data-theme="light"] .btn:hover { background: var(--btn-hover); }
  [data-theme="light"] .btn-primary { background: var(--accent); border-color: var(--accent); color: #fff; }
  [data-theme="light"] .btn-blue { background: #2563eb; border-color: #2563eb; color: #fff; }
  [data-theme="light"] .btn-danger { background: #dc2626; border-color: #dc2626; color: #fff; }
  [data-theme="light"] .btn-amber { background: #d97706; border-color: #d97706; color: #fff; }
  [data-theme="light"] .btn-purple { background: #7c3aed; border-color: #7c3aed; color: #fff; }
  [data-theme="light"] .pill-box,
  [data-theme="light"] .queue-item,
  [data-theme="light"] .target-pill,
  [data-theme="light"] .seg-switch,
  [data-theme="light"] #var-chips,
  [data-theme="light"] #pick-hover-bar,
  [data-theme="light"] .dbg-sec-pills { background: #f8fafc !important; border-color: var(--border) !important; color: var(--text); }
  [data-theme="light"] #right-drawer,
  [data-theme="light"] .dbg-wb-left,
  [data-theme="light"] .dbg-wb-right,
  [data-theme="light"] .dbg-wb-toolbar { background: #f8fafc; }
  [data-theme="light"] .step-card.cat-flow { background: #faf5ff; }
  [data-theme="light"] .step-card.is-muted { background: #f1f5f9; }
  [data-theme="light"] .step-hint { color: #0369a1; }
  [data-theme="light"] .step-tag { color: #0f172a; }
  [data-theme="light"] code { color: #1d4ed8; }
  [data-theme="light"] .dd-menu { background: #ffffff; border-color: var(--border); }
  [data-theme="light"] .seg-btn:hover { color: #0f172a; }
  [data-theme="light"] .seg-btn.active { color: #fff; }
  [data-theme="light"] .subtab-btn:hover { color: #0f172a; }
  [data-theme="light"] .log-box { background: #0f172a; color: #e2e8f0; }
  [data-theme="light"] #pick-text { color: #0f172a !important; }
  [data-theme="light"] .dbg-row { background: #ffffff; border-color: var(--border-soft); }
  [data-theme="light"] .dbg-row-sum { color: #334155; }
  [data-theme="light"] .var-ac-menu { background: #ffffff; color: #0f172a; }
  [data-theme="light"] .var-ac-item { color: #0f172a; }
  [data-theme="light"] .var-ac-item:hover, [data-theme="light"] .var-ac-item.active { background: #dcfce7; color: #064e3b; }
  [data-theme="light"] .preset-chip { background: #eff6ff; color: #1d4ed8; border-color: #bfdbfe; }

  /* ==================== v18.0 CLEAN CARDS, MULTI-SELECT BULK BAR & DROP INDICATORS ==================== */
  .step-card { position: relative; }
  .step-card.is-selected {
    border-color: var(--blue) !important;
    box-shadow: 0 0 0 1px var(--blue), 0 0 12px rgba(59,130,246,.22);
    background: rgba(59,130,246,.08);
  }
  .step-sel-chk {
    width: 14px; height: 14px; accent-color: var(--blue); cursor: pointer; flex-shrink: 0; margin: 0;
  }
  .step-num-pill {
    cursor: pointer; user-select: none; transition: background .12s, color .12s, border-color .12s;
    border: 1px solid transparent;
  }
  .step-num-pill:hover {
    background: rgba(59,130,246,.22); color: #93c5fd; border-color: var(--blue);
  }
  .step-num-input {
    width: 44px !important; padding: 1px 4px !important; font-size: 11px !important;
    font-family: Consolas, monospace; font-weight: 700; text-align: center;
    border-radius: 5px !important; border: 1px solid var(--blue) !important;
    background: #0b1120 !important; color: #fff !important;
  }
  .step-title-badge {
    font-size: 12px; font-weight: 700; color: var(--text); white-space: nowrap; flex-shrink: 0;
  }
  .step-dsl-chip {
    font-size: 10.5px; font-family: Consolas, monospace; color: var(--muted);
    background: rgba(15,23,42,.55); border: 1px solid var(--border-soft);
    padding: 1px 6px; border-radius: 4px; white-space: nowrap; flex-shrink: 0;
  }
  .step-status-pill {
    font-size: 10px; font-weight: 700; padding: 1px 6px; border-radius: 99px;
    white-space: nowrap; flex-shrink: 0;
  }
  .step-status-pill.bp { background: rgba(239,68,68,.2); color: #fca5a5; border: 1px solid rgba(239,68,68,.45); cursor: pointer; }
  .step-status-pill.off { background: rgba(245,158,11,.2); color: #fcd34d; border: 1px solid rgba(245,158,11,.45); cursor: pointer; }
  .step-status-pill.guard { background: rgba(16,185,129,.16); color: #6ee7b7; border: 1px solid rgba(16,185,129,.35); }

  /* Crisp Drop Indicator Lines with Label Pill */
  .step-card.drop-top { border-top: 3px solid var(--accent) !important; box-shadow: 0 -4px 12px rgba(16,185,129,.35); }
  .step-card.drop-bot { border-bottom: 3px solid var(--accent) !important; box-shadow: 0 4px 12px rgba(16,185,129,.35); }
  .step-card.drop-top::before,
  .step-card.drop-bot::after {
    content: attr(data-drop-hint);
    position: absolute; left: 16px; z-index: 30; pointer-events: none;
    background: var(--accent); color: #052e16; font-size: 10.5px; font-weight: 800;
    padding: 1px 8px; border-radius: 99px; letter-spacing: .2px;
    box-shadow: 0 2px 8px rgba(0,0,0,.45);
  }
  .step-card.drop-top::before { top: -11px; }
  .step-card.drop-bot::after { bottom: -11px; }

  /* Clean 3-Button Card Header + Popover Action Menu */
  .step-actions { display: flex; gap: 4px; align-items: center; flex-shrink: 0; }
  .step-icon-btn {
    width: 26px; height: 24px; padding: 0; display: inline-flex; align-items: center; justify-content: center;
    font-size: 12px; border-radius: 6px;
  }
  .step-menu-wrap { position: relative; }
  .step-popover {
    position: absolute; right: 0; top: 28px; z-index: 85; min-width: 178px;
    background: var(--surface); border: 1px solid var(--border); border-radius: 8px;
    padding: 5px; box-shadow: 0 12px 28px rgba(0,0,0,.5);
    display: none; flex-direction: column; gap: 2px;
  }
  .step-popover.open { display: flex; }
  .step-pop-item {
    display: flex; align-items: center; justify-content: space-between; gap: 8px;
    width: 100%; background: transparent; border: none; color: var(--text);
    padding: 6px 9px; border-radius: 5px; cursor: pointer; font-size: 12px; font-weight: 600; text-align: left;
  }
  .step-pop-item:hover { background: var(--panel-hover); }
  .step-pop-item.danger { color: #f87171; }
  .step-pop-item.danger:hover { background: rgba(239,68,68,.16); }
  .step-pop-sep { height: 1px; background: var(--border-soft); margin: 3px 4px; }

  /* Multi-Select Sticky Bulk Action Bar */
  .bulk-bar {
    display: none; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap;
    background: linear-gradient(90deg, rgba(30,58,138,.45), rgba(15,23,42,.92));
    border: 1px solid var(--blue); border-radius: 8px; padding: 7px 11px; margin-bottom: 10px;
    position: sticky; top: 0; z-index: 45; box-shadow: 0 6px 18px rgba(0,0,0,.35);
  }
  .bulk-bar.active { display: flex; }
  .bulk-count {
    font-size: 12px; font-weight: 700; color: #93c5fd; background: rgba(59,130,246,.2);
    border: 1px solid rgba(59,130,246,.45); padding: 2px 9px; border-radius: 99px;
  }

  /* Light Theme Overrides for v18.0 */
  [data-theme="light"] .step-card.is-selected { background: #eff6ff; }
  [data-theme="light"] .step-dsl-chip { background: #f1f5f9; color: #475569; border-color: #cbd5e1; }
  [data-theme="light"] .step-num-input { background: #ffffff !important; color: #0f172a !important; }
  [data-theme="light"] .step-popover { background: #ffffff; border-color: var(--border); box-shadow: 0 10px 26px rgba(15,23,42,.15); }
  [data-theme="light"] .bulk-bar { background: linear-gradient(90deg, #eff6ff, #f8fafc); border-color: #60a5fa; box-shadow: 0 6px 16px rgba(15,23,42,.1); }
  [data-theme="light"] .bulk-count { color: #1d4ed8; background: #dbeafe; border-color: #93c5fd; }
  [data-theme="light"] .step-status-pill.bp { background: #fee2e2; color: #b91c1c; border-color: #fca5a5; }
  [data-theme="light"] .step-status-pill.off { background: #fef3c7; color: #92400e; border-color: #fcd34d; }

  /* v18.1 Quick Delete Card Button & Live Smart Recorder HUD */
  .step-icon-btn.del-quick { color: var(--muted); }
  .step-icon-btn.del-quick:hover { background: rgba(239,68,68,.22); border-color: var(--red); color: #fca5a5; }
  [data-theme="light"] .step-icon-btn.del-quick:hover { background: #fee2e2; border-color: #ef4444; color: #dc2626; }
  .rec-hud-bar {
    display: none; flex-direction: column; align-items: stretch; gap: 6px;
    background: linear-gradient(90deg, rgba(153,27,27,.45), rgba(15,23,42,.94));
    border: 1px solid #ef4444; border-radius: 7px; padding: 7px 9px;
    box-shadow: 0 4px 14px rgba(239,68,68,.22);
  }
  .rec-hud-bar.active { display: flex; }
  .rec-hud-row { display: flex; align-items: center; justify-content: space-between; gap: 5px; flex-wrap: wrap; }
  .rec-hud-pill {
    font-size: 11px; font-weight: 800; color: #fecaca; background: rgba(220,38,38,.4);
    border: 1px solid rgba(248,113,113,.55); padding: 2px 8px; border-radius: 99px; white-space: nowrap;
  }
  .rec-hud-pill.paused {
    color: #fde68a; background: rgba(217,119,6,.35); border-color: rgba(251,191,36,.65);
  }
  .rec-mark-active-sel {
    border-color: #ef4444 !important; background: rgba(220,38,38,.28) !important; color: #fecaca !important; font-weight: 700;
  }
  .rec-mark-banner {
    display: none; align-items: center; justify-content: space-between; gap: 8px;
    background: rgba(220,38,38,.24); border: 1px dashed #f87171; border-radius: 6px;
    padding: 5px 9px; font-size: 11px; font-weight: 600; color: #fecaca;
  }
  .rec-mark-banner.open { display: flex; }
  #screen-grid.mark-pick-mode {
    border-color: #ef4444 !important; box-shadow: 0 0 0 2px rgba(239,68,68,.6) !important; cursor: crosshair !important;
  }
  .rec-last-step-bar {
    display: none; align-items: center; justify-content: space-between; gap: 6px; flex-wrap: wrap;
    background: rgba(15,23,42,.88); border: 1px solid var(--border); border-radius: 6px;
    padding: 5px 8px; font-size: 11px;
  }
  .rec-last-step-bar.open { display: flex; }
  .rec-last-code {
    font-family: Consolas, monospace; font-size: 11px; color: #34d399;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 260px;
  }
  /* v22.7 Clean Record Mode Workspace: sembunyikan semua tombol manual Pick & tampilkan F1-F24 penuh */
  #pane-picker.rec-active #picker-manual-card,
  #pane-picker.rec-active #picker-float-bar,
  #pane-picker.rec-active #picker-extra-opts,
  #pane-picker.rec-active #scan-form-panel,
  #pane-picker.rec-active #raw-field-list-panel,
  #pane-picker.rec-active #btn-picker-opts,
  #pane-picker.rec-active #picker-mode-switch,
  #pane-picker.rec-active #pick-hover-bar,
  #pane-picker.rec-active #btn-f13-toggle { display: none !important; }
  #pane-picker.rec-active #term-f13-row { display: flex !important; }
  #pane-picker.rec-active #screen-grid { min-height: 290px; }
  [data-theme="light"] .rec-hud-bar { background: linear-gradient(90deg, #fef2f2, #ffffff); border-color: #ef4444; }
  [data-theme="light"] .rec-hud-pill { background: #fee2e2; color: #b91c1c; border-color: #fca5a5; }
  [data-theme="light"] .rec-hud-pill.paused { background: #fef3c7; color: #92400e; border-color: #fcd34d; }
  [data-theme="light"] .rec-mark-active-sel { background: #fee2e2 !important; color: #991b1b !important; }
  [data-theme="light"] .rec-mark-banner { background: #fef2f2; color: #991b1b; }
  [data-theme="light"] .rec-last-step-bar { background: #f8fafc; }
  [data-theme="light"] .rec-last-code { color: #047857; }

  /* v18.2 Multi-Key Pinning & Collapsible Live Excel Data Strip */
  .s-cell.f-pin { background: rgba(6,182,212,.42) !important; color: #ffffff !important; border-bottom: 2px solid #06b6d4 !important; border-top: 1px solid #22d3ee; }
  .s-cell.f-drop-ok { background: rgba(16,185,129,.55) !important; color: #fff !important; outline: 2px solid #10b981; }
  .pick-pin-bar { display: none; flex-wrap: wrap; align-items: center; gap: 4px; margin-top: 6px; padding: 5px 7px; background: rgba(6,182,212,.10); border: 1px solid rgba(6,182,212,.4); border-radius: 6px; }
  .pick-pin-bar.open { display: flex; }
  .pick-pin-chip { display: inline-flex; align-items: center; gap: 4px; font-family: Consolas, monospace; font-size: 10.5px; font-weight: 700; padding: 2px 7px; border-radius: 99px; background: rgba(6,182,212,.22); color: #67e8f9; border: 1px solid rgba(34,211,238,.5); }
  .pick-pin-chip button { border: none; background: transparent; color: #cbd5e1; cursor: pointer; padding: 0 2px; font-weight: 800; font-size: 11px; }
  .pick-pin-chip button:hover { color: #f87171; }
  [data-theme="light"] .pick-pin-chip { background: #cffafe; color: #0e7490; border-color: #67e8f9; }
  [data-theme="light"] .pick-pin-chip button { color: #475569; }
  .excel-strip { background: var(--surface); border-top: 1px solid var(--border); flex-shrink: 0; }
  .excel-strip.collapsed .excel-strip-body { display: none; }
  .excel-strip-hdr { display: flex; align-items: center; gap: 8px; padding: 5px 12px; background: var(--panel); cursor: pointer; user-select: none; border-bottom: 1px solid var(--border-soft); }
  .excel-strip-body { max-height: 165px; display: flex; flex-direction: column; overflow: hidden; }
  .excel-strip-chips { display: flex; align-items: center; gap: 5px; padding: 5px 12px; overflow-x: auto; border-bottom: 1px solid var(--border-soft); flex-shrink: 0; }
  .excel-col-chip { font-family: Consolas, monospace; font-size: 11px; font-weight: 700; padding: 2px 8px; border-radius: 99px; background: rgba(16,185,129,.16); color: #34d399; border: 1px solid rgba(16,185,129,.45); cursor: grab; white-space: nowrap; user-select: none; }
  .excel-col-chip:hover { background: #10b981; color: #04100b; }
  [data-theme="light"] .excel-col-chip { background: #d1fae5; color: #047857; border-color: #6ee7b7; }
  .excel-strip-tbl { overflow: auto; flex: 1; font-size: 11.5px; }
  .excel-strip-tbl table { width: 100%; border-collapse: collapse; }
  .excel-strip-tbl th, .excel-strip-tbl td { padding: 4px 8px; border-bottom: 1px solid var(--border-soft); text-align: left; white-space: nowrap; }
  .excel-strip-tbl th { background: var(--panel); color: var(--muted); position: sticky; top: 0; font-weight: 700; }

  /* ==================== STUDIO 2.0 MODERN DESIGN SYSTEM (ON v18.2 ENGINE) ==================== */
  body { background: var(--bg); color: var(--text); font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; }
  code { font-family: "Cascadia Code", Consolas, monospace; color: #7dd3fc; }
  .topbar {
    height: 48px; padding: 0 14px; background: var(--topbar-bg);
    border-bottom: 1px solid var(--border); gap: 14px; user-select: none;
  }
  .brand { gap: 9px; font-weight: 800; font-size: 14px; letter-spacing: .3px; }
  .brand-logo {
    width: 26px; height: 26px; border-radius: 7px; flex-shrink: 0;
    background: linear-gradient(135deg, #2563eb, #06b6d4);
    display: inline-flex; align-items: center; justify-content: center;
    color: #fff; font-size: 12.5px; font-weight: 900; letter-spacing: -.4px;
    box-shadow: 0 2px 8px rgba(37,99,235,.38);
  }
  .badge {
    font-size: 10.5px; padding: 2px 8px; border-radius: 99px; font-weight: 700;
    background: var(--accent-soft); color: #60a5fa; border: 1px solid rgba(59,130,246,.35);
  }
  .tabs {
    display: flex; gap: 4px; background: var(--panel); padding: 3px;
    border-radius: 8px; border: 1px solid var(--border);
  }
  .tab-btn {
    border: none; background: transparent; color: var(--muted);
    padding: 5px 14px; border-radius: 6px; font-weight: 600; font-size: 12.5px;
    transition: all .15s;
  }
  .tab-btn:hover { color: var(--text); background: var(--panel-hover); }
  .tab-btn.active {
    background: var(--accent); color: #fff; border-color: transparent;
    box-shadow: 0 2px 8px rgba(37,99,235,.35);
  }
  .tab-btn.active .badge.cyan { background: rgba(255,255,255,.22); color: #fff; border-color: rgba(255,255,255,.35); }
  .app-footer { background: var(--footer-bg); border-top: 1px solid var(--border); padding: 5px 16px; }

  /* Cards, Inputs, Buttons */
  .card { background: var(--surface); border: 1px solid var(--border); border-radius: 10px; padding: 13px 14px; box-shadow: var(--shadow-sm); }
  .card h3 { font-size: 11px; font-weight: 800; letter-spacing: .65px; color: var(--muted); }
  input[type="text"], input[type="password"], input[type="number"], input[type="time"], input[type="date"], select, textarea {
    background: var(--input-bg); border: 1px solid var(--border); color: var(--text); border-radius: 6px;
  }
  input:focus, select:focus, textarea:focus {
    outline: none; border-color: var(--accent); box-shadow: 0 0 0 2px var(--accent-soft);
  }
  .btn {
    background: var(--btn-bg); border: 1px solid var(--border); color: var(--text);
    border-radius: 6px; font-weight: 600; transition: all .12s;
  }
  .btn:hover { background: var(--btn-hover); border-color: #384963; }
  .btn-primary { background: var(--accent); border-color: var(--accent); color: #fff; }
  .btn-primary:hover { background: var(--accent-h); border-color: var(--accent-h); color: #fff; }
  .btn-blue { background: #2563eb; border-color: #2563eb; color: #fff; }
  .btn-blue:hover { background: #1d4ed8; }
  .btn-danger { background: rgba(239,68,68,.16); border-color: rgba(239,68,68,.42); color: #f87171; }
  .btn-danger:hover { background: #ef4444; border-color: #ef4444; color: #fff; }
  .btn-amber { background: rgba(245,158,11,.16); border-color: rgba(245,158,11,.42); color: #fbbf24; }
  .btn-amber:hover { background: #d97706; border-color: #d97706; color: #fff; }
  .btn-purple { background: rgba(168,85,247,.16); border-color: rgba(168,85,247,.42); color: #c084fc; }
  .btn-purple:hover { background: #7e22ce; border-color: #7e22ce; color: #fff; }
  .pill-box, .queue-item, .mj-row-card, .job-card, .target-pill { background: var(--panel); border-color: var(--border); }
  .stat-box { background: var(--panel); border: 1px solid var(--border); border-radius: 8px; }
  .progress-wrap { background: var(--panel-hover); height: 8px; border-color: var(--border); }
  .progress-bar { background: linear-gradient(90deg, var(--accent), var(--ok)); }
  .log-box { background: #060a0f; border-color: var(--border); color: #cbd5e1; font-family: "Cascadia Code", Consolas, monospace; }

  /* Subbars, Segmented Switches & Sidebar */
  .tab-subbar, .mod-bar { background: var(--surface); border-bottom: 1px solid var(--border); }
  .subtab-btn { background: var(--panel); border-color: var(--border); color: var(--muted); border-radius: 7px; }
  .subtab-btn:hover { background: var(--panel-hover); color: var(--text); }
  .subtab-btn.active { background: var(--accent); border-color: var(--accent); color: #fff; box-shadow: 0 2px 6px rgba(37,99,235,.3); }
  .seg-switch { background: var(--input-bg); border: 1px solid var(--border); border-radius: 7px; }
  .seg-btn.active { background: var(--accent); color: #fff; }
  .sec-sidebar {
    width: 232px; min-width: 175px; max-width: 390px;
    background: var(--surface); border-right: 1px solid var(--border);
    padding: 9px; gap: 4px; overflow: hidden;
  }
  .sb-struct-list { flex-shrink: 0; display: flex; flex-direction: column; gap: 3px; max-height: 44%; overflow-y: auto; padding-right: 2px; }
  .sec-item {
    padding: 6px 9px; border-radius: 6px; color: var(--muted); border: 1px solid transparent; transition: all .12s;
  }
  .sec-item:hover { background: var(--panel); color: var(--text); }
  .sec-item.active { background: var(--accent-soft); color: #60a5fa; border-color: rgba(59,130,246,.35); }
  .sec-item.active .sec-cnt { background: var(--accent); color: #fff; }
  .h-resizer { background: var(--bg); border-color: var(--border-soft); }
  .h-resizer:hover, .h-resizer.is-resizing { background: var(--accent-soft); }
  .h-resizer:hover::after, .h-resizer.is-resizing::after { background: var(--accent); }
  .v-resizer:hover, .v-resizer.is-resizing { background: var(--accent-soft); }
  .v-resizer:hover::after, .v-resizer.is-resizing::after { background: var(--accent); }

  /* Always-Open Live Searchable Sidebar Action Toolbox (ALL 38 v18.2 Actions - Zero Grouping!) */
  .sb-actions-wrap {
    flex: 1; min-height: 150px; display: flex; flex-direction: column; gap: 5px;
    border-top: 1px solid var(--border); padding-top: 8px; margin-top: 4px; overflow: hidden;
  }
  .sb-act-hdr { display: flex; align-items: center; justify-content: space-between; gap: 4px; }
  .sb-act-hdr label { margin: 0; font-size: 10px; font-weight: 800; letter-spacing: .65px; color: var(--muted); }
  .sb-act-search { width: 100%; padding: 4px 8px !important; font-size: 11.5px !important; border-radius: 6px; }
  .sb-act-pills { display: flex; flex-wrap: wrap; gap: 3px; }
  .sb-act-pill {
    border: 1px solid var(--border); background: var(--panel); color: var(--muted);
    padding: 1px 6px; border-radius: 99px; font-size: 10px; font-weight: 700; cursor: pointer; transition: .12s;
  }
  .sb-act-pill:hover { color: var(--text); border-color: var(--accent); }
  .sb-act-pill.active { background: var(--accent); border-color: var(--accent); color: #fff; }
  .sb-act-list { flex: 1; overflow-y: auto; display: flex; flex-direction: column; gap: 3px; padding-right: 2px; }
  .sb-act-item {
    display: flex; align-items: center; gap: 6px; width: 100%; text-align: left;
    background: var(--panel); border: 1px solid var(--border-soft); border-radius: 6px;
    padding: 4px 7px; cursor: pointer; transition: all .12s; color: var(--text);
  }
  .sb-act-item:hover { background: var(--panel-hover); border-color: var(--accent); transform: translateX(1px); }
  .sb-act-dot { width: 7px; height: 7px; border-radius: 50%; flex-shrink: 0; }
  .sb-act-dot.cat-input { background: #3b82f6; }
  .sb-act-dot.cat-read { background: #10b981; }
  .sb-act-dot.cat-flow { background: #a855f7; }
  .sb-act-dot.cat-out { background: #f59e0b; }
  .sb-act-dot.cat-ui { background: #06b6d4; }
  .sb-act-cmd { font-family: "Cascadia Code", Consolas, monospace; font-size: 11px; font-weight: 700; color: var(--text); white-space: nowrap; }
  .sb-act-sub { font-size: 10px; color: var(--muted); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; flex: 1; min-width: 0; }

  /* Open 3-Column Action Palette Modal (ALL 38 Actions Visible & Searchable) */
  .pal-modal-box {
    background: var(--surface) !important; border: 1px solid #384963 !important;
    border-radius: 12px !important; box-shadow: var(--shadow-lg);
    padding: 16px !important; width: 840px !important; max-width: 95vw !important;
    max-height: 88vh !important; display: flex; flex-direction: column; overflow: hidden !important;
  }
  .pal-pills { display: flex; flex-wrap: wrap; gap: 5px; margin-top: 8px; }
  .pal-pill {
    border: 1px solid var(--border); background: var(--panel); color: var(--muted);
    padding: 3px 10px; border-radius: 99px; font-size: 11px; font-weight: 700; cursor: pointer; transition: .12s;
  }
  .pal-pill:hover { color: var(--text); border-color: var(--accent); }
  .pal-pill.active { background: var(--accent); border-color: var(--accent); color: #fff; }
  .pal-grid {
    display: grid !important; grid-template-columns: repeat(3, minmax(0, 1fr)) !important;
    gap: 8px !important; margin-top: 10px !important; overflow-y: auto; flex: 1; padding-right: 2px;
  }
  @media (max-width: 780px) { .pal-grid { grid-template-columns: repeat(2, minmax(0, 1fr)) !important; } }
  .pal-card {
    background: var(--panel); border: 1px solid var(--border); border-radius: 8px;
    padding: 9px 10px; cursor: pointer; text-align: left; transition: all .12s;
    display: flex; flex-direction: column; gap: 3px;
  }
  .pal-card:hover { border-color: var(--accent); background: var(--accent-soft); transform: translateY(-1px); }
  .pal-card-top { display: flex; align-items: center; justify-content: space-between; gap: 6px; }
  .pal-card-cmd { font-family: "Cascadia Code", Consolas, monospace; font-size: 12px; font-weight: 800; color: var(--text); }
  .pal-cat-tag { font-size: 9.5px; font-weight: 800; text-transform: uppercase; padding: 1px 6px; border-radius: 4px; letter-spacing: .3px; }
  .pal-cat-tag.cat-input { background: rgba(59,130,246,.18); color: #60a5fa; }
  .pal-cat-tag.cat-read { background: rgba(16,185,129,.18); color: #34d399; }
  .pal-cat-tag.cat-flow { background: rgba(168,85,247,.18); color: #c084fc; }
  .pal-cat-tag.cat-out { background: rgba(245,158,11,.18); color: #fbbf24; }
  .pal-cat-tag.cat-ui { background: rgba(6,182,212,.18); color: #22d3ee; }
  .pal-card-desc { font-size: 11px; color: var(--muted); line-height: 1.35; }

  /* Sleek Studio 2.0 Compact Step Cards */
  .canvas-sticky-head { background: var(--surface); border-bottom: 1px solid var(--border); padding: 9px 14px 8px; }
  .canvas-col { background: var(--bg); padding: 10px 14px; }
  .step-list-container { gap: 6px; }
  .step-card {
    background: var(--surface); border: 1px solid var(--border); border-left-width: 3px;
    border-radius: 8px; padding: 6px 10px; box-shadow: none;
  }
  .step-card:hover { border-color: #384963; box-shadow: 0 3px 10px rgba(0,0,0,.22); }
  .step-card.cat-input { border-left-color: #3b82f6; }
  .step-card.cat-read { border-left-color: #10b981; }
  .step-card.cat-flow { border-left-color: #a855f7; background: var(--surface); }
  .step-card.cat-out { border-left-color: #f59e0b; }
  .step-card.cat-ui { border-left-color: #06b6d4; }
  .step-card.is-muted { background: var(--bg); opacity: .52; }
  .step-card.is-selected { border-color: var(--accent) !important; background: rgba(59,130,246,.09); }
  .step-body {
    margin-top: 8px; padding: 9px 10px; background: var(--panel);
    border: 1px solid var(--border-soft); border-radius: 7px;
  }
  .nested-box { background: var(--bg); border-left-color: var(--accent); border-radius: 0 7px 7px 0; }
  .sub-builder-box, .cond-row, .subfill-slot-row { background: var(--input-bg); border-color: var(--border); }
  .step-dsl-chip { background: var(--panel); border-color: var(--border); color: var(--muted); }
  .step-popover, .dd-menu { background: var(--surface); border-color: #384963; box-shadow: var(--shadow-lg); }
  .bulk-bar {
    background: linear-gradient(90deg, rgba(37,99,235,.22), var(--surface));
    border-color: var(--accent); border-radius: 8px;
  }
  .step-card.drop-top { border-top: 3px solid var(--accent) !important; box-shadow: 0 -4px 12px rgba(59,130,246,.32); }
  .step-card.drop-bot { border-bottom: 3px solid var(--accent) !important; box-shadow: 0 4px 12px rgba(59,130,246,.32); }
  .step-card.drop-top::before, .step-card.drop-bot::after { background: var(--accent); color: #fff; }

  /* Right Drawer, 5250 Terminal Frame, Debug Workbench & Bottom Bars */
  #right-drawer { background: var(--surface); border-left: 1px solid var(--border); }
  #screen-grid {
    background: #04080a; border: 1px solid #1b3a2b; border-radius: 6px;
    font-family: "Cascadia Code", Consolas, monospace; color: #00ff66;
  }
  #screen-grid.ctrl-mode { border-color: var(--accent); box-shadow: 0 0 0 2px rgba(59,130,246,.35); }
  .term-bar, .term-keypad, .picker-dir-bar { background: var(--panel); border-color: var(--border); }
  #pick-hover-bar, #var-chips { background: var(--input-bg) !important; border-color: var(--border) !important; }
  .picker-act-tab.active { background: var(--accent); color: #fff; border-color: var(--accent); }
  .picker-act-pane + .picker-act-pane.active { margin-top: 6px; padding-top: 6px; border-top: 1px dashed var(--border-soft); }
  .picker-float-bar {
    background: linear-gradient(135deg, rgba(59,130,246,.16), rgba(6,182,212,.14));
    border-color: var(--accent);
  }
  #bottom-debug-bar { background: var(--panel); border: 1px solid var(--border); }
  #dbg-log-drawer { background: #060a0f !important; }
  .dbg-wb-toolbar, .dbg-wb-left { background: var(--surface); }
  .dbg-wb-right { background: var(--bg); }
  .dbg-sec-pills { background: var(--panel); }
  .dbg-sec-pill { background: var(--surface); border-color: var(--border); }
  .dbg-sec-pill.active { background: var(--accent); color: #fff; border-color: var(--accent); }
  .dbg-row { background: var(--surface); border-color: var(--border-soft); }
  .dbg-screen-box { background: #04080a; border-color: #1b3a2b; color: #00ff66; }
  .var-ac-menu { background: var(--surface); border-color: var(--accent); }
  .var-ac-item:hover, .var-ac-item.active { background: var(--accent-soft); color: #fff; }
  .cmdk-box { background: var(--surface); border-color: var(--accent); }
  .cmdk-item:hover, .cmdk-item.active { background: var(--accent-soft); }

  /* Studio 2.0 Crisp Light Theme Overrides */
  [data-theme="light"] {
    --bg: #f3f6fb;
    --surface: #ffffff;
    --panel: #f8fafd;
    --panel-hover: #eaf0f8;
    --border: #d6e0ec;
    --border-soft: #e2e8f0;
    --text: #132033;
    --muted: #4b5f78;
    --accent: #2563eb;
    --accent-h: #1d4ed8;
    --accent-soft: rgba(37,99,235,.10);
    --ok: #059669;
    --ok-soft: rgba(5,150,105,.12);
    --topbar-bg: #ffffff;
    --footer-bg: #ffffff;
    --input-bg: #ffffff;
    --btn-bg: #f8fafd;
    --btn-hover: #eaf0f8;
    --shadow-sm: 0 2px 8px rgba(15,23,42,.06);
    --shadow-lg: 0 18px 42px rgba(15,23,42,.16);
  }
  [data-theme="light"] .badge { background: rgba(37,99,235,.10); color: #1d4ed8; border-color: rgba(37,99,235,.32); }
  [data-theme="light"] .tabs { background: #f1f5f9; border-color: var(--border); }
  [data-theme="light"] .tab-btn.active { background: var(--accent); color: #fff; box-shadow: 0 2px 8px rgba(37,99,235,.28); }
  [data-theme="light"] .sec-sidebar,
  [data-theme="light"] #right-drawer,
  [data-theme="light"] .canvas-sticky-head,
  [data-theme="light"] .tab-subbar,
  [data-theme="light"] .mod-bar { background: #ffffff; }
  [data-theme="light"] .sec-item.active { background: rgba(37,99,235,.10); color: #1d4ed8; border-color: rgba(37,99,235,.32); }
  [data-theme="light"] .step-card { background: #ffffff; border-color: var(--border); }
  [data-theme="light"] .step-card.cat-flow { background: #ffffff; }
  [data-theme="light"] .step-body { background: #f8fafd; border-color: var(--border-soft); }
  [data-theme="light"] .nested-box { background: #f3f6fb; }
  [data-theme="light"] .sub-builder-box,
  [data-theme="light"] .cond-row,
  [data-theme="light"] .subfill-slot-row { background: #ffffff; border-color: var(--border); }
  [data-theme="light"] .btn-primary { background: #2563eb; border-color: #2563eb; color: #fff; }
  [data-theme="light"] .btn-danger { background: #fee2e2; border-color: #fca5a5; color: #b91c1c; }
  [data-theme="light"] .btn-danger:hover { background: #dc2626; border-color: #dc2626; color: #fff; }
  [data-theme="light"] .btn-amber { background: #fef3c7; border-color: #fcd34d; color: #b45309; }
  [data-theme="light"] .btn-amber:hover { background: #d97706; color: #fff; }
  [data-theme="light"] .btn-purple { background: #f3e8ff; border-color: #d8b4fe; color: #7e22ce; }
  [data-theme="light"] .btn-purple:hover { background: #7c3aed; color: #fff; }
  [data-theme="light"] .sb-act-item { background: #f8fafd; border-color: var(--border-soft); }
  [data-theme="light"] .sb-act-item:hover { background: #eff6ff; border-color: #2563eb; }
  [data-theme="light"] .pal-card { background: #f8fafd; border-color: var(--border); }
  [data-theme="light"] .pal-card:hover { background: #eff6ff; border-color: #2563eb; }
  [data-theme="light"] .pal-cat-tag.cat-input { background: #dbeafe; color: #1d4ed8; }
  [data-theme="light"] .pal-cat-tag.cat-read { background: #d1fae5; color: #047857; }
  [data-theme="light"] .pal-cat-tag.cat-flow { background: #f3e8ff; color: #7e22ce; }
  [data-theme="light"] .pal-cat-tag.cat-out { background: #fef3c7; color: #b45309; }
  [data-theme="light"] .pal-cat-tag.cat-ui { background: #cffafe; color: #0e7490; }
  [data-theme="light"] .term-bar,
  [data-theme="light"] .term-keypad,
  [data-theme="light"] .picker-dir-bar { background: #f8fafd; border-color: var(--border); }
  [data-theme="light"] .kbtn { background: #ffffff; color: #132033; border-color: #cbd5e1; }
  [data-theme="light"] .kbtn.k-act { background: #059669; color: #fff; border-color: #059669; }
  [data-theme="light"] .kbtn.k-warn { background: #d97706; color: #fff; border-color: #d97706; }
  [data-theme="light"] #bottom-debug-bar { background: #f8fafd; border-color: var(--border); }
  [data-theme="light"] #dbg-last-line { color: #334155 !important; }
  [data-theme="light"] #wb-status-line { background: #f8fafd !important; color: #334155 !important; }
  [data-theme="light"] .var-ac-item:hover, [data-theme="light"] .var-ac-item.active { background: #dbeafe; color: #1e3a8a; }

  /* ==================== v19.0 ENTERPRISE MINIMALIST (GITHUB / LINEAR / STRIPE CALIBER) ==================== */
  /* Default: Crisp Enterprise Light (Zero Neon, Zero Rainbow Soup, Calm Corporate Banking Palette) */
  :root, [data-theme="light"] {
    --bg: #f6f8fa;
    --surface: #ffffff;
    --panel: #f6f8fa;
    --panel-hover: #eef1f5;
    --border: #d8dee4;
    --border-soft: #e6ebf1;
    --text: #1f2328;
    --muted: #59636e;
    --accent: #0969da;
    --accent-h: #0550ae;
    --accent-soft: rgba(9,105,218,.09);
    --ok: #1a7f37;
    --ok-soft: rgba(26,127,55,.10);
    --blue: #0969da;
    --purple: #6e40c9;
    --amber: #9a6700;
    --red: #cf222e;
    --cyan: #0e7490;
    --topbar-bg: #ffffff;
    --footer-bg: #ffffff;
    --input-bg: #ffffff;
    --btn-bg: #ffffff;
    --btn-hover: #f3f4f6;
    --shadow-sm: none;
    --shadow-lg: 0 12px 32px rgba(31,35,40,.14);
  }
  /* 1-Click Toggle: Matte Graphite Dark (Calm Neutral Charcoal — Zero Navy Glare, Zero Neon) */
  [data-theme="dark"] {
    --bg: #111317;
    --surface: #16191f;
    --panel: #1c2028;
    --panel-hover: #232833;
    --border: #2a303c;
    --border-soft: #222732;
    --text: #e6edf3;
    --muted: #8b949e;
    --accent: #3b82f6;
    --accent-h: #2563eb;
    --accent-soft: rgba(59,130,246,.14);
    --ok: #3fb950;
    --ok-soft: rgba(63,185,80,.12);
    --blue: #58a6ff;
    --purple: #a371f7;
    --amber: #d29922;
    --red: #f85149;
    --cyan: #39c5cf;
    --topbar-bg: #16191f;
    --footer-bg: #16191f;
    --input-bg: #111317;
    --btn-bg: #1c2028;
    --btn-hover: #252b36;
    --shadow-sm: none;
    --shadow-lg: 0 16px 40px rgba(0,0,0,.55);
  }

  /* Clean Typography & Flat Surface Hierarchy */
  body { background: var(--bg); color: var(--text); font-size: 13px; -webkit-font-smoothing: antialiased; }
  code { font-family: "Cascadia Code", Consolas, monospace; font-size: 11.5px; color: var(--text); background: var(--panel); padding: 1px 4px; border-radius: 4px; }
  label { font-size: 11.5px; font-weight: 600; color: var(--muted); }

  /* Calm Topbar with GitHub-Style Underline Tabs (Zero Chunky Blue Pills!) */
  .topbar {
    height: 46px; padding: 0 16px; background: var(--topbar-bg);
    border-bottom: 1px solid var(--border); gap: 16px;
  }
  .brand { gap: 8px; font-weight: 700; font-size: 13.5px; letter-spacing: -.1px; color: var(--text); }
  .brand-logo {
    width: 24px; height: 24px; border-radius: 6px;
    background: var(--text); color: var(--surface);
    font-size: 12px; font-weight: 800; letter-spacing: 0; box-shadow: none;
  }
  .badge, [data-theme="light"] .badge {
    font-size: 10.5px; font-weight: 600; padding: 1px 7px; border-radius: 99px;
    background: var(--panel); color: var(--muted); border: 1px solid var(--border);
  }
  .badge.cyan { background: var(--panel); color: var(--accent); border-color: var(--border); }
  .badge.warn { background: rgba(210,153,34,.12); color: var(--amber); border-color: rgba(210,153,34,.35); }
  .badge.err { background: rgba(207,34,46,.10); color: var(--red); border-color: rgba(207,34,46,.32); }

  .tabs {
    display: flex; align-items: stretch; gap: 4px; height: 46px;
    background: transparent !important; border: none !important; padding: 0 !important; border-radius: 0 !important;
  }
  .tab-btn {
    background: transparent !important; border: none !important; border-bottom: 2px solid transparent !important;
    border-radius: 0 !important; box-shadow: none !important;
    color: var(--muted); padding: 0 12px; font-size: 12.5px; font-weight: 600;
    display: inline-flex; align-items: center; gap: 5px; transition: color .12s, border-color .12s;
  }
  .tab-btn:hover { color: var(--text); background: transparent !important; }
  .tab-btn.active {
    color: var(--text) !important; font-weight: 700;
    border-bottom: 2px solid var(--accent) !important; background: transparent !important;
  }
  .tab-btn.active .badge.cyan { background: var(--accent-soft); color: var(--accent); border-color: transparent; }

  /* Clean Underline Sub-Tabs (Single Run / Multi-Job / Scheduler & Assets) */
  .tab-subbar {
    height: 38px; padding: 0 16px; background: var(--surface);
    border-bottom: 1px solid var(--border); gap: 10px;
  }
  .subtab-btn {
    background: transparent !important; border: none !important; border-bottom: 2px solid transparent !important;
    border-radius: 0 !important; box-shadow: none !important;
    color: var(--muted); padding: 8px 10px; font-size: 12px; font-weight: 600;
  }
  .subtab-btn:hover { color: var(--text); background: transparent !important; }
  .subtab-btn.active {
    color: var(--accent) !important; border-bottom: 2px solid var(--accent) !important;
    background: transparent !important; font-weight: 700;
  }

  /* Restraint Rule: Calm Neutral Outline Buttons Everywhere + 1 Single Primary Accent! */
  .btn {
    background: var(--btn-bg); border: 1px solid var(--border); color: var(--text);
    border-radius: 6px; font-weight: 500; font-size: 12px; padding: 5px 10px;
    box-shadow: none !important; transition: background .12s, border-color .12s, color .12s;
  }
  .btn:hover:not(:disabled) { background: var(--btn-hover); border-color: #b6c0cc; }
  [data-theme="dark"] .btn:hover:not(:disabled) { border-color: #3d4555; }
  .btn-sm { padding: 3.5px 8px; font-size: 11.5px; }

  /* Only btn-primary gets solid corporate accent (flat, zero neon glow) */
  .btn-primary {
    background: var(--accent) !important; border-color: var(--accent) !important;
    color: #ffffff !important; font-weight: 600;
  }
  .btn-primary:hover:not(:disabled) { background: var(--accent-h) !important; border-color: var(--accent-h) !important; }

  /* Kill Rainbow Soup: secondary colored buttons become calm neutral outlines with gentle hover tint */
  .btn-blue, .btn-purple, .btn-amber, .btn-danger {
    background: var(--btn-bg) !important; border-color: var(--border) !important;
    color: var(--text) !important; font-weight: 500;
  }
  .btn-blue:hover:not(:disabled) { background: var(--accent-soft) !important; border-color: var(--accent) !important; color: var(--accent) !important; }
  .btn-purple:hover:not(:disabled) { background: rgba(110,64,201,.09) !important; border-color: var(--purple) !important; color: var(--purple) !important; }
  .btn-amber:hover:not(:disabled) { background: rgba(154,103,0,.10) !important; border-color: var(--amber) !important; color: var(--amber) !important; }
  .btn-danger { color: var(--red) !important; }
  .btn-danger:hover:not(:disabled) { background: rgba(207,34,46,.10) !important; border-color: var(--red) !important; color: var(--red) !important; }

  /* Segmented Switches: Clean Subtle Gray Track + Crisp White Active Chip (Like macOS / Linear) */
  .seg-switch { background: var(--panel); border: 1px solid var(--border); border-radius: 6px; padding: 2px; }
  .seg-btn { color: var(--muted); padding: 3px 9px; font-size: 11.5px; font-weight: 500; border-radius: 4px; }
  .seg-btn:hover { color: var(--text); }
  .seg-btn.active {
    background: var(--surface) !important; color: var(--text) !important;
    font-weight: 600; box-shadow: 0 1px 2px rgba(0,0,0,.08);
  }
  .seg-btn.active.is-dbg { color: var(--amber) !important; }

  /* Cards, Inputs & Run Tab */
  .card {
    background: var(--surface); border: 1px solid var(--border);
    border-radius: 8px; padding: 13px 14px; box-shadow: none !important;
  }
  .card h3 { font-size: 11px; font-weight: 700; letter-spacing: .5px; color: var(--muted); margin-bottom: 10px; }
  .stat-box { background: var(--surface); border: 1px solid var(--border); border-radius: 8px; padding: 10px 12px; }
  .stat-box .num { font-size: 18px; font-weight: 700; font-family: "Cascadia Code", Consolas, monospace; }
  .pill-box, .queue-item, .mj-row-card, .job-card { background: var(--panel); border: 1px solid var(--border-soft); border-radius: 7px; }
  .target-pill { background: var(--panel); border: 1px solid var(--border-soft); color: var(--muted); font-size: 11px; }
  input[type="text"], input[type="password"], input[type="number"], input[type="time"], input[type="date"], select, textarea {
    background: var(--input-bg); border: 1px solid var(--border); color: var(--text);
    border-radius: 6px; padding: 5px 8px; font-size: 12.5px;
  }
  input:focus, select:focus, textarea:focus { border-color: var(--accent); box-shadow: 0 0 0 2px var(--accent-soft); }
  .progress-wrap { background: var(--panel-hover); border: none; height: 6px; }
  .progress-bar { background: var(--accent); }
  .step-run-card {
    background: var(--surface); border: 1px solid var(--border); border-radius: 8px;
    padding: 8px 11px; display: flex; flex-direction: column; gap: 6px;
  }
  .step-run-head {
    display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap;
    font-size: 11.8px; color: var(--muted);
  }
  .step-run-head .step-run-meta { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
  .step-run-head .step-run-num { color: var(--text); font-weight: 700; font-family: Consolas, monospace; }
  .step-run-head .step-run-lbl {
    font-family: Consolas, monospace; font-size: 11.3px; color: var(--cyan);
    max-width: 420px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  }
  .progress-bar-step { background: linear-gradient(90deg, var(--cyan), var(--accent)); transition: width .22s ease; height: 100%; width: 0%; }
  .log-box {
    background: #16191f; color: #d0d7de; border: 1px solid var(--border);
    border-radius: 8px; font-size: 11.8px;
  }

  /* Designer Toolbar & Sidebar (Zero Visual Clutter) */
  .mod-bar {
    padding: 6px 14px; background: var(--surface); border-bottom: 1px solid var(--border);
    gap: 7px; font-size: 12px;
  }
  .sec-sidebar {
    width: 224px; min-width: 175px; background: var(--surface);
    border-right: 1px solid var(--border); padding: 10px 8px; gap: 4px;
  }
  .sec-item {
    padding: 5px 8px; border-radius: 6px; font-size: 12px; font-weight: 500;
    color: var(--muted); border: 1px solid transparent;
  }
  .sec-item:hover { background: var(--panel); color: var(--text); }
  .sec-item.active {
    background: var(--accent-soft) !important; color: var(--accent) !important;
    border-color: transparent !important; font-weight: 600;
  }
  .sec-cnt { background: var(--panel); color: var(--muted); font-weight: 600; }
  .sec-item.active .sec-cnt { background: var(--accent); color: #fff; }

  /* Always-Open 38-Action Sidebar Toolbox: Flat, Ultra-Clean List */
  .sb-actions-wrap { border-top: 1px solid var(--border-soft); padding-top: 8px; margin-top: 4px; gap: 5px; }
  .sb-act-pill {
    background: transparent; border: 1px solid transparent; color: var(--muted);
    padding: 2px 6px; border-radius: 5px; font-size: 10.5px; font-weight: 600;
  }
  .sb-act-pill:hover { background: var(--panel); color: var(--text); }
  .sb-act-pill.active { background: var(--panel-hover); color: var(--text); border-color: var(--border); }
  .sb-act-item {
    background: transparent !important; border: 1px solid transparent !important;
    border-radius: 5px; padding: 3.5px 6px; gap: 6px;
  }
  .sb-act-item:hover { background: var(--panel) !important; border-color: var(--border-soft) !important; transform: none; }
  .sb-act-dot { width: 5px; height: 5px; opacity: .8; }
  .sb-act-cmd { font-size: 11px; font-weight: 600; color: var(--text); }
  .sb-act-sub { font-size: 10.5px; color: var(--muted); }

  /* Variable Chips (Clean Neutral Pills in Light & Dark) */
  .var-chip {
    font-size: 11px; font-family: "Cascadia Code", Consolas, monospace;
    padding: 2px 7px; border-radius: 5px; cursor: pointer;
    background: var(--surface); border: 1px solid var(--border); color: var(--text);
    transition: border-color .12s, background .12s;
  }
  .var-chip:hover { border-color: var(--accent); background: var(--accent-soft); color: var(--accent); }
  .var-chip.is-builtin { color: var(--muted); }
  .var-chip.is-table { color: var(--amber); }

  /* Ultra-Clean 1-Line Compact Step Cards (Zero Cyan Text Wall, Zero Loud Play Squares!) */
  .canvas-sticky-head {
    position: relative; z-index: 60 !important;
    background: var(--surface); border-bottom: 1px solid var(--border);
    padding: 8px 14px; gap: 6px;
  }
  .dd-menu { z-index: 120 !important; }
  .btn-chips-toggle.is-on {
    color: var(--accent) !important; background: var(--accent-soft) !important;
    border-color: var(--accent) !important; font-weight: 700;
  }
  .canvas-col { background: var(--bg); padding: 10px 14px; }
  .step-list-container { gap: 5px; }
  .step-card {
    background: var(--surface) !important; border: 1px solid var(--border) !important;
    border-left: 3px solid var(--border) !important; border-radius: 7px;
    padding: 6px 10px; box-shadow: none !important;
  }
  .step-card:hover { border-color: #b6c0cc !important; }
  [data-theme="dark"] .step-card:hover { border-color: #3d4555 !important; }
  .step-card.cat-input { border-left-color: #3b82f6 !important; }
  .step-card.cat-read { border-left-color: #16a34a !important; }
  .step-card.cat-flow { border-left-color: #7c3aed !important; }
  .step-card.cat-out { border-left-color: #d97706 !important; }
  .step-card.cat-ui { border-left-color: #0891b2 !important; }
  .step-card.is-selected { border-color: var(--accent) !important; background: var(--accent-soft) !important; }
  .step-card.is-muted { opacity: .48; }

  /* CRITICAL DECLUTTER: Hide long hint paragraphs when card is collapsed; calm muted gray when expanded! */
  .step-card.is-collapsed .step-hint { display: none !important; }
  .step-hint { font-size: 11px; color: var(--muted) !important; margin-top: 6px; line-height: 1.4; }

  /* Step Number Pill & Ghost Icon Actions on Cards */
  .step-num-pill {
    background: var(--panel) !important; color: var(--muted) !important;
    border: 1px solid var(--border-soft) !important; font-weight: 600; font-size: 10.5px;
  }
  .step-num-pill:hover { border-color: var(--accent) !important; color: var(--accent) !important; }
  .step-title-badge { font-size: 12.5px; font-weight: 600; color: var(--text); }
  .step-dsl-chip {
    background: var(--panel) !important; color: var(--muted) !important;
    border: 1px solid var(--border-soft) !important; font-size: 10.5px;
  }
  .collapse-summary { color: var(--muted); font-size: 11.5px; }

  /* Ghost Card Action Buttons (Clean & Quiet Until Hover!) */
  .step-actions { gap: 2px; }
  .step-actions .step-icon-btn {
    width: 25px; height: 24px; border-radius: 5px;
    background: transparent !important; border: 1px solid transparent !important;
    color: var(--muted) !important; box-shadow: none !important;
  }
  .step-actions .step-icon-btn:hover {
    background: var(--panel-hover) !important; border-color: var(--border) !important; color: var(--text) !important;
  }
  .step-actions .step-icon-btn[data-act="play"] { color: var(--accent) !important; }
  .step-actions .step-icon-btn[data-act="play"]:hover {
    background: var(--accent-soft) !important; border-color: var(--accent) !important; color: var(--accent) !important;
  }
  .step-actions .step-icon-btn.del-quick:hover {
    background: rgba(207,34,46,.10) !important; border-color: var(--red) !important; color: var(--red) !important;
  }

  .step-body {
    margin-top: 8px; padding: 10px 11px; background: var(--panel);
    border: 1px solid var(--border-soft); border-radius: 6px;
  }
  .nested-box { background: var(--bg); border-left: 2px solid var(--border); padding: 8px 10px; }
  .sub-builder-box, .cond-row, .subfill-slot-row { background: var(--surface); border-color: var(--border-soft); }
  .bulk-bar {
    z-index: 15 !important; padding: 6px 10px !important; gap: 6px !important; margin-bottom: 8px !important;
    background: var(--surface) !important; border: 1px solid var(--accent) !important; box-shadow: 0 4px 12px rgba(0,0,0,.08);
  }
  .bulk-bar .btn { padding: 3px 8px; font-size: 11px; }
  .bulk-count { background: var(--accent-soft); color: var(--accent); border-color: transparent; font-size: 11px; padding: 2px 8px; }

  /* Decluttered Right-Pane Screen Picker 5250 (Flat Slim Controls + Crisp Embedded Terminal) */
  #right-drawer { background: var(--surface); border-left: 1px solid var(--border); }
  #pane-picker { padding: 8px 10px; gap: 6px; }
  .term-bar, .picker-dir-bar {
    background: transparent !important; border: none !important;
    border-bottom: 1px solid var(--border-soft) !important;
    border-radius: 0 !important; padding: 3px 0 5px !important;
  }
  #screen-grid {
    background: #08110c; border: 1px solid var(--border); border-radius: 6px;
    color: #22c55e; font-family: "Cascadia Code", Consolas, monospace;
  }
  #screen-grid.ctrl-mode { border-color: var(--accent); box-shadow: 0 0 0 2px var(--accent-soft); }
  #pick-hover-bar {
    background: var(--panel) !important; border: 1px solid var(--border-soft) !important;
    color: var(--muted) !important; padding: 4px 8px !important; min-height: 24px !important; font-size: 11px !important;
  }
  .picker-act-tabs { gap: 2px; border-bottom: 1px solid var(--border-soft); padding-bottom: 0; margin-top: 6px; }
  .picker-act-tab {
    flex: initial; padding: 4px 9px; border: none; border-bottom: 2px solid transparent;
    border-radius: 0; background: transparent; color: var(--muted); font-size: 11px; font-weight: 600;
  }
  .picker-act-tab:hover { color: var(--text); background: transparent; }
  .picker-act-tab.active {
    background: transparent !important; color: var(--accent) !important;
    border-bottom: 2px solid var(--accent) !important; border-color: transparent transparent var(--accent) transparent !important;
  }
  #picker-actions-body .btn {
    background: var(--surface) !important; border: 1px solid var(--border) !important;
    color: var(--text) !important; font-size: 11px; font-weight: 500; padding: 4px 6px;
  }
  #picker-actions-body .btn:hover:not(:disabled) {
    background: var(--panel-hover) !important; border-color: var(--accent) !important; color: var(--accent) !important;
  }
  #picker-actions-body .btn.btn-primary {
    background: var(--accent) !important; border-color: var(--accent) !important; color: #fff !important; font-weight: 600;
  }
  .pick-pin-bar { background: var(--panel); border-color: var(--border); }
  .pick-pin-chip { background: var(--surface); color: var(--accent); border-color: var(--border); }

  /* Live Data Preview Strip (Clean Corporate Spreadsheet Style, Zero Clipping!) */
  .excel-strip { display: flex; flex-direction: column !important; background: var(--surface); border-top: 1px solid var(--border); min-width: 0; overflow: hidden; }
  .excel-strip-hdr {
    display: flex; align-items: center; justify-content: space-between; gap: 8px;
    background: var(--surface); border-bottom: 1px solid var(--border-soft);
    padding: 5px 10px; min-width: 0; flex-wrap: nowrap; overflow: hidden;
  }
  .excel-strip-left { display: flex; align-items: center; gap: 6px; min-width: 0; flex: 1 1 auto; overflow: hidden; }
  .excel-strip-actions { display: flex; align-items: center; gap: 5px; flex-shrink: 0; }
  .excel-strip-actions .btn { padding: 3px 8px; font-size: 11px; white-space: nowrap; flex-shrink: 0; }
  .excel-strip-body { max-height: 215px !important; display: flex; flex-direction: column; overflow: hidden; }
  .excel-strip-hint {
    font-size: 10.5px; color: var(--muted); padding: 3px 12px;
    border-bottom: 1px solid var(--border-soft); flex-shrink: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }
  .excel-col-chip {
    background: var(--panel) !important; color: var(--text) !important;
    border: 1px solid var(--border) !important; font-weight: 600; font-size: 11px;
  }
  .excel-col-chip:hover { background: var(--accent) !important; color: #fff !important; border-color: var(--accent) !important; }
  .excel-strip-tbl th { background: var(--panel); color: var(--muted); font-size: 11px; }

  /* Open 3-Column Action Palette Modal (Clean Neutral Cards) */
  .pal-modal-box { background: var(--surface) !important; border: 1px solid var(--border) !important; box-shadow: var(--shadow-lg); }
  .pal-pill { background: var(--panel); border: 1px solid var(--border-soft); color: var(--muted); }
  .pal-pill.active { background: var(--text); border-color: var(--text); color: var(--surface); }
  .pal-card { background: var(--surface); border: 1px solid var(--border); }
  .pal-card:hover, .pal-card.is-active {
    border-color: var(--accent) !important; background: var(--accent-soft) !important;
    box-shadow: 0 0 0 1px var(--accent-soft); transform: none;
  }
  input[type="search"] {
    width: 100%; background: var(--input-bg); color: var(--text);
    border: 1px solid var(--border); border-radius: 6px; padding: 6px 10px;
    font-size: 12.5px; outline: none; transition: border-color .14s;
    -webkit-appearance: none; appearance: none;
  }
  input[type="search"]:focus { border-color: var(--accent); box-shadow: 0 0 0 2px var(--accent-soft); }
  input[type="search"]::-webkit-search-decoration,
  input[type="search"]::-webkit-search-cancel-button,
  input[type="search"]::-webkit-search-results-button,
  input[type="search"]::-webkit-search-results-decoration { -webkit-appearance: none; appearance: none; display: none; }
  .pal-cat-tag { background: var(--panel) !important; color: var(--muted) !important; border: 1px solid var(--border-soft); }

  /* Clean Footer */
  .app-footer { background: var(--footer-bg); border-top: 1px solid var(--border); font-size: 11px; color: var(--muted); padding: 4px 16px; }

  /* ==================== v20.1 CLEAN DYNAMIC LEFT-NAV SHELL + CONTEXTUAL DESIGNER RAIL ==================== */
  body { display: flex; flex-direction: row; height: 100vh; overflow: hidden; }
  .app-shell { display: flex; flex: 1; width: 100%; height: 100%; overflow: hidden; min-width: 0; }
  .left-rail {
    width: 204px; flex-shrink: 0; display: flex; flex-direction: column;
    background: var(--surface); border-right: 1px solid var(--border);
    padding: 12px 10px 10px; gap: 6px; user-select: none; z-index: 20; overflow: hidden;
  }
  .rail-brand {
    display: flex; align-items: center; gap: 9px; padding: 4px 6px 11px;
    border-bottom: 1px solid var(--border-soft); margin-bottom: 2px; flex-shrink: 0;
  }
  .rail-brand-text { display: flex; flex-direction: column; min-width: 0; }
  .rail-brand-name { font-size: 13px; font-weight: 700; color: var(--text); line-height: 1.15; letter-spacing: -.01em; }
  .rail-brand-ver { font-size: 10px; font-weight: 600; color: var(--muted); margin-top: 2px; }
  .rail-nav { display: flex; flex-direction: column; gap: 2px; flex-shrink: 0; }
  .rail-nav .tab-btn {
    width: 100%; justify-content: flex-start; gap: 9px;
    padding: 7px 10px; border-radius: 7px; border: 1px solid transparent !important;
    background: transparent; color: var(--muted); font-size: 12.5px; font-weight: 600;
    text-align: left; display: flex; align-items: center; transition: .12s;
  }
  .rail-nav .tab-btn:hover { background: var(--panel-hover); color: var(--text); }
  .rail-nav .tab-btn.active {
    background: var(--accent-soft) !important; color: var(--accent) !important;
    border-color: transparent !important; font-weight: 700;
  }
  .rail-nav .tab-ico { width: 16px; text-align: center; font-size: 13px; opacity: .85; flex-shrink: 0; }

  /* Contextual Designer Section inside Left Rail (separated by clean horizontal line) */
  .rail-designer-tools {
    display: none; flex-direction: column; gap: 8px; flex: 1; min-height: 0;
    margin-top: 6px; padding-top: 10px; border-top: 1px solid var(--border);
    overflow: hidden;
  }
  .rail-designer-tools.active { display: flex; }
  .rail-mode-switch {
    display: grid; grid-template-columns: 1fr 1fr; gap: 3px; width: 100%;
    padding: 3px; border-radius: 8px; background: var(--panel); border: 1px solid var(--border-soft);
    flex-shrink: 0;
  }
  .rail-mode-switch .seg-btn {
    padding: 5px 5px; font-size: 11px; border-radius: 6px; text-align: center;
    display: inline-flex; align-items: center; justify-content: center; gap: 4px;
    white-space: nowrap; overflow: hidden;
  }
  .rail-bp-pill {
    font-size: 9.5px; padding: 0 5px; border-radius: 99px; line-height: 1.4;
    background: rgba(148,163,184,.2); font-family: Consolas, monospace; font-weight: 700;
  }
  .rail-design-only {
    display: flex; flex-direction: column; gap: 6px; flex: 1; min-height: 0; overflow: hidden;
  }
  .rail-add-btn {
    width: 100%; padding: 8px 10px !important; font-size: 12.5px !important; font-weight: 700 !important;
    border-radius: 8px !important; display: flex; align-items: center; justify-content: center; gap: 6px;
    flex-shrink: 0;
  }
  .rail-sec-hdr {
    display: flex; align-items: center; justify-content: space-between;
    padding: 4px 6px 2px; font-size: 10px; font-weight: 700; letter-spacing: .06em;
    text-transform: uppercase; color: var(--muted); flex-shrink: 0;
  }
  .rail-sub-btn {
    width: 100%; display: flex; align-items: center; justify-content: space-between; gap: 6px;
    padding: 6px 9px; border-radius: 7px; border: 1px solid transparent;
    background: transparent; color: var(--muted); font-size: 12px; font-weight: 600;
    cursor: pointer; text-align: left; transition: .12s;
  }
  .rail-sub-btn:hover { background: var(--panel-hover); color: var(--text); }
  .rail-sub-btn.active { background: var(--accent-soft); color: var(--accent); font-weight: 700; }
  .rail-sub-btn .sec-cnt {
    font-size: 10px; padding: 1px 6px; border-radius: 99px;
    background: var(--panel); color: var(--muted); border: 1px solid var(--border-soft);
  }
  .rail-sub-btn.active .sec-cnt { background: rgba(37,99,235,.16); color: var(--accent); border-color: transparent; }
  .rail-sub-list {
    flex: 1; min-height: 0; overflow-y: auto; display: flex; flex-direction: column; gap: 2px;
    padding-right: 2px;
  }
  .rail-sub-del {
    opacity: .45; color: var(--red); font-size: 11px; padding: 0 3px; border-radius: 4px;
    transition: opacity .12s;
  }
  .rail-sub-btn:hover .rail-sub-del { opacity: 1; }
  .rail-spacer { flex: 1; min-height: 4px; }

  .rail-footer {
    border-top: 1px solid var(--border-soft); padding-top: 8px; margin-top: auto;
    display: flex; flex-direction: column; gap: 5px; flex-shrink: 0;
  }
  .rail-util-row { display: flex; gap: 5px; }
  .rail-util-row .btn { flex: 1; justify-content: center; font-size: 11px; padding: 5px 6px; }
  .app-content-col { flex: 1; min-width: 0; display: flex; flex-direction: column; overflow: hidden; background: var(--bg); }
  .app-content-col .main { flex: 1; min-height: 0; overflow: hidden; display: flex; }

  /* v20.4 Designer Clean Header + Dynamic Right Play Status Bar + Focused Top Flow Nav */
  .des-file-bar {
    display: flex; align-items: center; justify-content: space-between; gap: 10px;
    padding: 7px 14px; background: var(--surface); border-bottom: 1px solid var(--border-soft);
    flex-shrink: 0; flex-wrap: wrap;
  }
  .des-file-left { display: flex; align-items: center; gap: 8px; min-width: 0; flex-wrap: wrap; flex-shrink: 0; }
  #bottom-debug-bar.des-play-bar {
    display: none; align-items: center; gap: 8px; margin-left: auto;
    min-width: 0; max-width: 100%; padding: 3px 8px;
    background: var(--panel); border: 1px solid var(--border); border-radius: 8px;
    flex-wrap: nowrap; overflow: hidden;
  }
  #bottom-debug-bar.des-play-bar .play-bar-info {
    display: flex; align-items: center; gap: 7px; min-width: 0; flex: 1 1 auto; overflow: hidden;
  }
  #bottom-debug-bar.des-play-bar #dbg-state-badge { flex-shrink: 0; white-space: nowrap; }
  #bottom-debug-bar.des-play-bar #dbg-last-line {
    font-family: Consolas, monospace; font-size: 11px; color: var(--muted);
    overflow: hidden; text-overflow: ellipsis; white-space: nowrap; min-width: 0; max-width: 240px;
  }
  #bottom-debug-bar.des-play-bar .play-bar-btns {
    display: flex; align-items: center; gap: 4px; flex-shrink: 0;
  }
  #bottom-debug-bar.des-play-bar .play-bar-btns .btn {
    flex-shrink: 0; white-space: nowrap; padding: 3px 8px; font-size: 11px;
  }
  #dbg-log-drawer.des-log-drawer {
    display: none; max-height: 145px; overflow-y: auto;
    background: #0b1120; color: #e2e8f0; border-bottom: 1px solid var(--border);
    padding: 7px 14px; font-family: Consolas, monospace; font-size: 11px;
    white-space: pre-wrap; flex-shrink: 0;
  }
  .btn-hide-off.is-on {
    color: var(--amber) !important; background: rgba(217,119,6,.13) !important;
    border-color: rgba(217,119,6,.45) !important; font-weight: 700;
  }
  .des-subnav-bar {
    display: flex; align-items: center; justify-content: space-between; gap: 8px;
    padding: 0 14px; min-height: 40px; background: var(--surface); border-bottom: 1px solid var(--border);
    flex-shrink: 0; flex-wrap: wrap;
  }
  .des-sec-tabs { display: flex; align-items: center; gap: 2px; flex-wrap: wrap; }
  .des-sec-tab {
    display: inline-flex; align-items: center; gap: 5px; padding: 9px 11px;
    background: transparent; border: none; border-bottom: 2px solid transparent;
    color: var(--muted); font-size: 12px; font-weight: 600; cursor: pointer; transition: .12s;
  }
  .des-sec-tab:hover { color: var(--text); }
  .des-sec-tab.active { color: var(--accent); border-bottom-color: var(--accent); font-weight: 700; }
  .des-sec-tab .sec-cnt {
    font-size: 10px; padding: 1px 6px; border-radius: 99px;
    background: var(--panel); color: var(--muted); border: 1px solid var(--border-soft);
  }
  .des-sec-tab.active .sec-cnt { background: var(--accent-soft); color: var(--accent); border-color: transparent; }

  /* Step Card: Clean 4-Action Header (Select | Play | Disable | Delete) */
  .step-actions .step-icon-btn {
    display: inline-flex; align-items: center; justify-content: center;
  }
  .step-actions .step-icon-btn[data-act="toggle-en"].is-off {
    color: var(--amber) !important; background: rgba(217,119,6,.12) !important; border-color: rgba(217,119,6,.35) !important;
  }
  .step-actions .step-icon-btn[data-act="toggle-en"]:hover {
    color: var(--amber) !important; background: rgba(217,119,6,.10) !important; border-color: var(--amber) !important;
  }

  /* Collapsible Screen Picker Extra Options Drawer */
  .picker-extra-opts {
    display: none; flex-direction: column; gap: 6px;
    padding: 8px 10px; background: var(--panel); border: 1px solid var(--border-soft); border-radius: 7px;
  }
  .picker-extra-opts.open { display: flex; }

  /* v20.0+ Comfortable, Spacious, Light/Dark-Native Debug Workbench */
  .dbg-wb { background: var(--bg); }
  .dbg-wb-toolbar {
    padding: 10px 16px !important; gap: 12px !important;
    background: var(--surface) !important; border-bottom: 1px solid var(--border) !important;
  }
  .dbg-wb-toolbar .btn {
    padding: 6px 13px !important; font-size: 12px !important; font-weight: 600 !important;
    border-radius: 7px !important; min-height: 32px;
  }
  .dbg-wb-toolbar select {
    padding: 6px 10px !important; font-size: 12px !important; min-height: 32px;
    border-radius: 7px !important;
  }
  .dbg-status-strip {
    display: flex; align-items: center; justify-content: space-between; gap: 10px;
    padding: 7px 16px; background: var(--panel); border-bottom: 1px solid var(--border-soft);
    font-family: Consolas, monospace; font-size: 11.5px; color: var(--text);
  }
  .dbg-wb-left {
    width: 44%; background: var(--surface) !important; border-right: 1px solid var(--border);
  }
  .dbg-wb-right {
    background: var(--bg) !important; padding: 12px 14px !important; gap: 10px !important;
  }
  .dbg-sec-pills {
    padding: 9px 12px !important; gap: 6px !important;
    background: var(--surface) !important; border-bottom: 1px solid var(--border-soft) !important;
  }
  .dbg-sec-pill {
    padding: 4px 11px !important; font-size: 11.5px !important;
    background: var(--panel) !important; color: var(--muted) !important; border: 1px solid var(--border-soft) !important;
  }
  .dbg-sec-pill.active {
    background: var(--accent-soft) !important; color: var(--accent) !important; border-color: var(--accent) !important;
  }
  .dbg-sec-pill.btn-hide-off.is-on {
    background: rgba(217,119,6,.14) !important; color: var(--amber) !important; border-color: rgba(217,119,6,.45) !important; font-weight: 700 !important;
  }
  .dbg-step-list { padding: 10px 12px !important; }
  .dbg-row {
    padding: 8px 11px !important; gap: 9px !important; margin-bottom: 6px !important;
    border-radius: 8px !important; background: var(--surface) !important;
    border: 1px solid var(--border-soft) !important; border-left: 3px solid var(--blue) !important;
  }
  .dbg-row:hover { border-color: var(--border) !important; background: var(--panel-hover) !important; }
  .dbg-row.is-bp-hit {
    border-color: #f59e0b !important; background: rgba(245,158,11,.13) !important;
    box-shadow: 0 0 0 1px rgba(245,158,11,.4) !important;
  }
  .dbg-row .step-tag {
    background: var(--accent-soft) !important; color: var(--accent) !important;
    border: 1px solid var(--border-soft) !important; padding: 2px 8px !important;
    border-radius: 6px !important; font-weight: 700 !important;
  }
  .dbg-row-play {
    opacity: .88 !important; min-width: 28px; height: 26px;
    display: inline-flex; align-items: center; justify-content: center;
  }
  .dbg-row-sum { color: var(--text) !important; font-size: 12px !important; }
  .bp-dot { width: 15px !important; height: 15px !important; flex-shrink: 0; }
  #wb-pane-vars {
    background: var(--surface) !important; border: 1px solid var(--border) !important; color: var(--text) !important;
  }
  #wb-pane-vars td { color: var(--text); }
  #wb-pane-vars tr.dbg-var-changed td { color: var(--accent) !important; font-weight: 700; }
  #btn-cmdk { display: flex !important; width: 100%; align-items: center; justify-content: space-between; gap: 6px; }
  /* v22.6 Screen Activity Trace Replay Viewer */
  .trace-modal-box { width: min(1180px, 96vw); max-height: 92vh; background: var(--panel); border: 1px solid var(--border); border-radius: 12px; padding: 14px 16px; display: flex; flex-direction: column; box-shadow: 0 24px 60px rgba(0,0,0,.55); }
  .trace-toolbar { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; padding: 7px 10px; border-radius: 8px; background: var(--surface); border: 1px solid var(--border); margin-bottom: 10px; }
  .trace-body-grid { display: grid; grid-template-columns: 330px minmax(0, 1fr); gap: 10px; min-height: 0; flex: 1; overflow: hidden; }
  @media (max-width: 900px) { .trace-body-grid { grid-template-columns: 1fr; } }
  .trace-list-pane { border: 1px solid var(--border); border-radius: 8px; background: var(--surface); overflow-y: auto; max-height: 68vh; }
  .trace-item { padding: 7px 9px; border-bottom: 1px solid var(--border-soft); cursor: pointer; font-size: 11.5px; transition: background .12s; }
  .trace-item:hover { background: var(--panel-soft); }
  .trace-item.active { background: var(--accent-soft); border-left: 3px solid var(--accent); }
  .trace-item.is-err { border-left: 3px solid var(--red); }
  .trace-screen-pane { display: flex; flex-direction: column; min-width: 0; min-height: 0; }
  .trace-meta-bar { padding: 7px 10px; border-radius: 8px 8px 0 0; border: 1px solid var(--border); border-bottom: none; background: var(--surface); font-size: 11.5px; display: flex; justify-content: space-between; flex-wrap: wrap; gap: 6px; }
  .trace-5250-screen { background: #060b08; color: #4ade80; font-family: Consolas, "Courier New", monospace; font-size: 12.5px; line-height: 1.38; border: 1px solid var(--border); border-radius: 0 0 8px 8px; padding: 8px 10px; overflow: auto; max-height: 62vh; white-space: pre; }
  .trace-row { display: block; padding: 0 4px; border-left: 3px solid transparent; }
  .trace-row-num { color: #475569; user-select: none; margin-right: 6px; }
  .trace-row.diff-changed { background: rgba(245, 158, 11, 0.16); border-left-color: #f59e0b; color: #fef08a; }

  /* ==================== MODERN SPACIOUS CARDS + UNIFIED ACTIONS + AUTO-SCAN CTRL+K ==================== */
  .step-card {
    border-radius: 10px;
    border-left-width: 4px !important;
    transition: border-color .15s, box-shadow .15s, background .15s;
  }
  .step-card:hover { box-shadow: 0 3px 12px rgba(15, 23, 42, 0.08); }
  .step-card.cat-input { border-left-color: #3b82f6 !important; }
  .step-card.cat-read  { border-left-color: #0d9488 !important; }
  .step-card.cat-out   { border-left-color: #d97706 !important; }
  .step-card.cat-flow  { border-left-color: #7c3aed !important; }
  .step-card.cat-ui    { border-left-color: #6366f1 !important; }
  .step-card.cat-danger { border-left-color: #dc2626 !important; }
  .step-card .step-head { padding: 8px 11px; gap: 8px; }
  .step-card .step-body { padding: 10px 12px 11px 12px; }
  .step-sub-badge {
    display: inline-flex; align-items: center; gap: 4px;
    font-size: 11px; font-weight: 700; letter-spacing: .2px;
    padding: 2px 8px; border-radius: 6px; white-space: nowrap;
    background: var(--accent-soft); color: var(--accent);
    border: 1px solid rgba(59, 130, 246, .22);
  }
  .step-sub-badge.cat-read { background: rgba(13, 148, 136, .13); color: #0f766e; border-color: rgba(13, 148, 136, .25); }
  [data-theme="dark"] .step-sub-badge.cat-read { color: #2dd4bf; }
  .step-sub-badge.cat-out { background: rgba(217, 119, 6, .13); color: #b45309; border-color: rgba(217, 119, 6, .25); }
  [data-theme="dark"] .step-sub-badge.cat-out { color: #fbbf24; }
  .step-sub-badge.cat-flow, .step-sub-badge.cat-ui { background: rgba(124, 58, 237, .12); color: #6d28d9; border-color: rgba(124, 58, 237, .24); }
  [data-theme="dark"] .step-sub-badge.cat-flow, [data-theme="dark"] .step-sub-badge.cat-ui { color: #c4b5fd; }
  .step-sub-badge.cat-danger { background: rgba(220, 38, 38, .13); color: #b91c1c; border-color: rgba(220, 38, 38, .28); }
  [data-theme="dark"] .step-sub-badge.cat-danger { color: #f87171; }
  .step-feat-pill {
    display: inline-flex; align-items: center;
    font-size: 10px; font-weight: 600; padding: 1px 6px; border-radius: 5px;
    background: var(--surface); border: 1px solid var(--border); color: var(--muted);
    white-space: nowrap;
  }
  .step-feat-pill.is-hi { border-color: rgba(217, 119, 6, .35); color: #b45309; background: rgba(245, 158, 11, .10); }
  [data-theme="dark"] .step-feat-pill.is-hi { color: #fbbf24; }
  .step-mode-bar {
    display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
    padding: 6px 9px; margin-bottom: 8px; border-radius: 7px;
    background: var(--surface); border: 1px solid var(--border-soft);
  }
  .step-mode-bar-left { display: flex; align-items: center; gap: 8px; flex: 1; min-width: 190px; }
  .step-mode-bar-lbl { font-size: 10.5px; font-weight: 700; text-transform: uppercase; letter-spacing: .35px; color: var(--muted); white-space: nowrap; }
  .step-mode-bar select { width: auto; min-width: 185px; max-width: 280px; padding: 4px 8px; font-size: 12px; font-weight: 600; }
  .step-mode-dsl-tag { font-family: Consolas, monospace; font-size: 10.5px; color: var(--muted); opacity: .82; }
  details.step-adv-box {
    margin-top: 8px; border: 1px solid var(--border-soft); border-radius: 7px;
    background: var(--surface); padding: 0;
  }
  details.step-adv-box > summary {
    cursor: pointer; list-style: none; padding: 6px 10px; font-size: 11px; font-weight: 600;
    color: var(--muted); display: flex; align-items: center; justify-content: space-between; user-select: none;
  }
  details.step-adv-box > summary::-webkit-details-marker { display: none; }
  details.step-adv-box[open] > summary { border-bottom: 1px solid var(--border-soft); color: var(--text); }
  .step-adv-body { padding: 8px 10px 9px 10px; }
  .top-cmdk-trigger {
    display: inline-flex; align-items: center; justify-content: space-between; gap: 10px;
    padding: 5px 10px; border-radius: 8px; border: 1px solid var(--border);
    background: var(--surface); color: var(--muted); font-size: 12px; cursor: pointer;
    min-width: 215px; max-width: 310px; transition: border-color .15s, background .15s, color .15s;
  }
  .top-cmdk-trigger:hover { border-color: var(--accent); color: var(--text); background: var(--panel); }
  .pal-modes-row { display: flex; flex-wrap: wrap; gap: 4px; margin-top: 6px; }
  .pal-mode-chip {
    font-size: 9.5px; font-weight: 600; padding: 1px 6px; border-radius: 4px;
    background: var(--surface); border: 1px solid var(--border-soft); color: var(--muted);
  }
  .cmdk-right-wrap { display: inline-flex; align-items: center; gap: 6px; flex-shrink: 0; }
  .cmdk-toggle-pill {
    font-size: 10px; font-weight: 700; padding: 2px 7px; border-radius: 5px;
    border: 1px solid var(--border); font-family: Consolas, monospace;
  }
  .cmdk-toggle-pill.is-on { background: rgba(16, 185, 129, .15); color: #059669; border-color: rgba(16, 185, 129, .35); }
  [data-theme="dark"] .cmdk-toggle-pill.is-on { color: #34d399; }
  .cmdk-toggle-pill.is-off { background: var(--surface); color: var(--muted); }
  .cmdk-go-btn {
    font-size: 10px; font-weight: 600; padding: 2px 6px; border-radius: 4px;
    border: 1px solid var(--border); background: var(--panel); color: var(--muted); cursor: pointer;
  }
  .cmdk-go-btn:hover { border-color: var(--accent); color: var(--accent); }
</style>
</head>
<body>

<div class="app-shell">
  <aside class="left-rail" id="app-left-rail">
    <div class="rail-brand">
      <div class="brand-logo">R</div>
      <div class="rail-brand-text">
        <span class="rail-brand-name">RPA AS/400 Studio</span>
        <span class="rail-brand-ver">Enterprise 5250 &middot; 1-EXE</span>
      </div>
    </div>
    <nav class="rail-nav">
      <button id="tab-btn-run" class="tab-btn active" onclick="switchTab('run', this)" title="Jalankan workflow (Single Run, Multi-Job, Scheduler)"><span class="tab-ico">&#9654;</span><span>Run</span></button>
      <button id="tab-btn-designer" class="tab-btn" onclick="switchTab('designer', this)" title="Rancang &amp; debug workflow visual + Screen Picker 5250"><span class="tab-ico">&#9998;</span><span>Designer</span></button>
      <button id="tab-btn-monitor" class="tab-btn" onclick="switchTab('monitor', this)" title="Pantau job aktif dan riwayat eksekusi"><span class="tab-ico">&#9678;</span><span>Monitor</span><span id="nav-mon-badge" class="badge cyan" style="margin-left:auto;padding:1px 6px;font-size:10px;display:none;">0</span></button>
      <button id="tab-btn-assets" class="tab-btn" onclick="switchTab('assets', this)" title="Kelola brankas password, tabel rules, dan profil email OWA"><span class="tab-ico">&#9783;</span><span>Assets</span></button>
    </nav>

    <!-- CONTEXTUAL DESIGNER CONTROLS IN LEFT RAIL (DIVIDER LINE BELOW MAIN NAV) -->
    <div id="rail-designer-tools" class="rail-designer-tools">
      <div class="rail-mode-switch" title="Pindah cepat antara Visual Designer dan Debug Workbench">
        <button id="btn-mode-design" class="seg-btn active" onclick="setDesignerWorkspaceMode('design')"><span>&#9998; Design</span></button>
        <button id="btn-mode-debug" class="seg-btn" onclick="setDesignerWorkspaceMode('debug')"><span>Debug</span><span id="bp-count-lbl" class="rail-bp-pill">0</span></button>
      </div>

      <div id="rail-designer-design-only" class="rail-design-only">
        <div style="display:flex;flex-direction:column;gap:5px;flex-shrink:0;">
          <button id="btn-rail-add-action" class="btn btn-primary rail-add-btn" onclick="openPaletteFromRail()" title="Tambah langkah baru dari 19 aksi inti RPA">+ Add Action</button>
          <button id="btn-rail-snippet" class="btn rail-add-btn" style="padding:6px 10px !important;font-size:12px !important;font-weight:600 !important;" onclick="openSnippetFromRail()" title="Sisipkan paket langkah siap pakai (Snippet Login, Cek Error, dll.)">+ Snippet</button>
          <button id="btn-rail-data-preview" class="btn rail-add-btn" style="display:none;padding:6px 10px !important;font-size:12px !important;font-weight:600 !important;" onclick="toggleDataPreviewFromRail()" title="Buka atau tutup pratinjau 5 baris data Excel/CSV/TXT (hanya muncul bila file data dipilih)">&#9638; Data Preview</button>
        </div>

        <div class="rail-sec-hdr"><span>Config</span></div>
        <button class="rail-sub-btn" id="rail-sec-header" data-sec="header" onclick="selectSection('header')" title="Pengaturan umum: Emulator (PCOMM/ACS), sesi, data file, &amp; folder">
          <span>&#9881; Settings</span>
        </button>
        <button class="rail-sub-btn" id="sec-tab-tables" data-sec="tables" style="display:none;" onclick="selectSection('tables')" title="Tabel referensi [TABLE] untuk lookup otomatis">
          <span>&#9783; Tables</span><span class="sec-cnt" id="cnt-tables">0</span>
        </button>

        <div class="rail-sec-hdr" style="margin-top:4px;">
          <span>Subflows (<span id="cnt-subs">0</span>)</span>
          <button class="btn btn-sm" style="padding:1px 6px;font-size:11px;line-height:1.2;" onclick="addSubroutine()" title="Tambah blok subflow [SUB: NAMA] baru">+</button>
        </div>
        <div id="sub-list" class="rail-sub-list"></div>
      </div>
    </div>

    <div id="rail-empty-spacer" class="rail-spacer"></div>

    <div class="rail-footer">
      <button id="btn-cmdk" class="btn btn-sm" onclick="openCmdK()" title="Quick Command Palette (Ctrl+K)"><span>&#8984; Quick Search</span><span style="font-size:10px;opacity:.7;font-family:Consolas,monospace;">Ctrl+K</span></button>
      <div class="rail-util-row">
        <button id="btn-theme-toggle" class="btn btn-sm" onclick="toggleTheme()" title="Switch Light / Dark Theme">&#9790; Dark</button>
        <button class="btn btn-sm" onclick="shutdownApp()" title="Tutup aplikasi RPA Studio">Exit</button>
      </div>
    </div>
  </aside>

  <div class="app-content-col">
    <div class="main">
  <!-- ================= TAB 1: RUN (SINGLE RUN | MULTI-JOB | SCHEDULER) ================= -->
  <div id="view-run" class="view active">
    <div class="tab-shell">
      <div class="tab-subbar">
        <div class="row" style="gap:6px;flex-wrap:wrap;">
          <button id="rsub-btn-single" class="subtab-btn active" onclick="switchRunSubTab('single', this)">&#9654; Single Run</button>
          <button id="rsub-btn-multijob" class="subtab-btn" onclick="switchRunSubTab('multijob', this)">&#128640; Multi-Job</button>
          <button id="rsub-btn-scheduler" class="subtab-btn" onclick="switchRunSubTab('scheduler', this)">&#128197; Scheduler</button>
        </div>
        <span class="hint" style="margin:0;">Stop: <b>SHIFT+ESC</b> &middot; Pause: <b>SHIFT+F9</b></span>
      </div>

      <!-- SUB-TAB 1A: SINGLE RUN -->
      <div id="run-sub-single" class="run-subpane active">
        <div class="runner-layout">
          <div class="runner-left">
            <div class="card">
              <h3>1. Workflow Source</h3>
              <div class="row">
                <label class="chk"><input type="radio" name="runSrc" value="file" checked onchange="toggleRunSrc()"> File in <code>configs\</code></label>
                <label class="chk"><input type="radio" name="runSrc" value="designer" onchange="toggleRunSrc()"> Current Designer Workflow</label>
              </div>
              <div id="run-src-file" class="mt-8">
                <div class="row">
                  <select id="run-cfg-select" onchange="loadRunnerConfigHeaders();syncAllButtonStates()"></select>
                  <button class="btn btn-sm" onclick="refreshConfigList()">Refresh</button>
                  <button class="btn btn-sm" onclick="browseRunnerConfig()">Browse</button>
                  <button id="btn-edit-selected-cfg" class="btn btn-sm btn-blue" onclick="openSelectedConfigInDesigner()" disabled>Edit</button>
                </div>
              </div>
              <div id="run-src-designer" class="mt-8" style="display:none;">
                <div class="pill-box" style="font-size:12px;">
                  Current Designer Workflow: <b id="run-active-mod-name">-</b>
                </div>
              </div>
              <div class="row mt-8">
                <button id="btn-validate" class="btn btn-sm btn-purple" style="flex:1;" onclick="runPreflightCheck()" disabled>&#10004; Validate</button>
                <button id="btn-add-queue" class="btn btn-sm" style="flex:1;" onclick="addCurrentToQueue()" disabled>+ Add to Queue</button>
              </div>
            </div>

            <div class="card">
              <h3>2. 5250 Session (PCOMM / IBM ACS) &amp; Data</h3>
              <label>Target 5250 Session</label>
              <div class="row">
                <select id="run-session" onchange="onSessionChange();syncAllButtonStates()"></select>
                <button id="btn-detect-session" class="btn btn-sm" onclick="detectPcommSessions()">Scan Sessions</button>
              </div>
              <div id="session-busy-banner" class="busy-banner"></div>
              <div id="session-title-hint" class="hint">Klik "Scan Sessions" untuk deteksi otomatis PCOMM / IBM ACS atau pilih AUTO untuk meluncurkan profil .ws / .hod baru.</div>

              <div class="pill-box mt-10">
                <div class="row" style="justify-content:space-between;">
                  <label class="chk"><input type="checkbox" id="run-use-data" checked onchange="toggleDataModeUI()"><b>Use Data File</b></label>
                  <select id="run-data-mode" style="width:96px;" onchange="toggleDataModeUI()" title="Format file data sumber: Excel (.xlsx), CSV (.csv), atau Text (.txt)">
                    <option value="excel">Excel</option>
                    <option value="csv">CSV</option>
                    <option value="txt">Text</option>
                  </select>
                </div>
                <div id="run-data-hint" class="hint">Aktif: bot membaca baris data &amp; menjalankan blok [LOOP].</div>
              </div>

              <div id="run-none-out-wrap" class="mt-8" style="display:none;">
                <label title="Opsional: isi jika mode None ingin menyimpan hasil save:, save_img:, atau read_subfile: ke file Excel baru">Output Excel File (optional)</label>
                <div class="row">
                  <input type="text" id="run-none-out-path" placeholder="Empty = no Excel output (e.g. data\hasil.xlsx)" oninput="syncAllButtonStates()">
                  <button class="btn btn-sm" onclick="browseRunnerNoneOutput()" title="Pilih lokasi file Excel output baru (.xlsx)">Browse</button>
                </div>
              </div>

              <div id="run-data-fields" class="mt-8">
                <label id="run-src-label">Source Excel File</label>
                <div class="row">
                  <input type="text" id="run-excel-path" placeholder="e.g. data\data.xlsx" onchange="inspectRunnerExcel()" oninput="syncAllButtonStates()">
                  <button class="btn btn-sm" onclick="browseRunnerData()">Browse</button>
                  <button class="btn btn-sm btn-blue" id="btn-preview-excel" onclick="openExcelPreviewModal()" disabled>Preview 5 Rows</button>
                </div>

                <div id="run-excel-only">
                  <div class="row mt-8" style="gap:8px;align-items:flex-end;">
                    <div style="flex:1;"><label>Data Sheet</label><select id="run-sheet-select" onchange="updateExcelColsFromSelectedSheet()"></select></div>
                    <label class="chk" style="padding-bottom:6px;"><input type="checkbox" id="run-skip-done" checked onchange="toggleSkipCustomUI()"> Skip Completed</label>
                  </div>
                  <div id="run-skip-custom-wrap" class="pill-box mt-6" style="padding:7px 9px;">
                    <div class="grid-2" style="gap:7px;">
                      <div>
                        <label title="1 atau beberapa kolom penanda selesai (pisah koma, mis. STATUS atau BEFORE, AFTER — semua kolom harus terpenuhi)">Skip Column(s)</label>
                        <input type="text" id="run-skip-cols" list="run-skip-cols-list" value="STATUS" placeholder="e.g. STATUS or BEFORE, AFTER">
                        <datalist id="run-skip-cols-list"></datalist>
                      </div>
                      <div>
                        <label title="Aturan penentu baris sudah selesai: cocok nilai teks, kolom terisi, sudah ada gambar, atau keduanya">Skip Condition</label>
                        <select id="run-skip-cond" onchange="toggleSkipCustomUI()">
                          <option value="value">Value Matches</option>
                          <option value="not_empty">Not Empty</option>
                          <option value="has_image">Has Image</option>
                          <option value="not_empty_or_image">Not Empty or Image</option>
                        </select>
                      </div>
                    </div>
                    <div id="run-skip-vals-wrap" class="mt-6">
                      <label title="Daftar nilai sukses dipisah koma (tidak peka huruf besar/kecil)">Done Values</label>
                      <input type="text" id="run-skip-vals" value="BERHASIL, OK, DONE, SUKSES" placeholder="BERHASIL, OK, DONE">
                    </div>
                  </div>
                  <div class="row mt-6" style="flex-wrap:wrap;gap:12px;">
                    <label class="chk"><input type="checkbox" id="run-inplace" checked onchange="toggleInplaceUI()"> Update Source File</label>
                    <label class="chk" title="Hanya memproses ulang baris Excel dengan STATUS GAGAL/ERROR/FAIL"><input type="checkbox" id="run-retry-failed-only" onchange="syncAllButtonStates()"> Retry Failed Only</label>
                  </div>
                  <div id="run-out-wrap" class="mt-8" style="display:none;">
                    <label>Separate Output File</label>
                    <div class="row"><input type="text" id="run-out-path" placeholder="e.g. data\report.xlsx" oninput="syncAllButtonStates()"><button class="btn btn-sm" onclick="browseRunnerOutput()">Browse</button></div>
                  </div>
                  <details class="adv-accordion">
                    <summary>Advanced Data Options (Row Range, Summary &amp; Backup)</summary>
                    <div class="adv-accordion-body">
                      <div class="grid-3">
                        <div><label>Start Row</label><input type="number" id="run-start-row" value="1" min="1"></div>
                        <div><label>End Row (0=All)</label><input type="number" id="run-end-row" value="0" min="0"></div>
                        <div><label title="Posisi sheet ringkasan hasil RPA di workbook Excel (Right = sheet paling kanan, Left = sheet paling kiri)">Summary Pos</label><select id="run-summary-pos" title="Posisi sheet Summary: Right = paling kanan, Left = paling kiri"><option value="last">Right</option><option value="first">Left</option></select></div>
                      </div>
                      <div class="row mt-8" style="gap:12px;flex-wrap:wrap;">
                        <label class="chk"><input type="checkbox" id="run-auto-backup" checked> Auto-Backup Excel</label>
                      </div>
                    </div>
                  </details>
                </div>

                <div id="run-non-excel-out" class="mt-8" style="display:none;">
                  <label>Output File (optional)</label>
                  <div class="row"><input type="text" id="run-non-excel-out-path" placeholder="e.g. data\output.txt" oninput="syncAllButtonStates()"><button class="btn btn-sm" onclick="browseRunnerOutputNonExcel()">Browse</button></div>
                </div>
              </div>
            </div>

            <div class="card">
              <h3>3. Execution Controls</h3>
              <div class="row" style="gap:8px;">
                <button id="btn-start-run" class="btn btn-primary" style="flex:1;padding:10px;font-size:13px;" onclick="startRunner(false)" disabled>&#9654; Start</button>
                <button id="btn-test-1row" class="btn btn-blue" style="flex:1;padding:10px;" onclick="startRunner(true)" disabled>&#9655; Test 1 Row</button>
              </div>
              <div class="row mt-8" style="gap:8px;">
                <button id="btn-retry-failed" class="btn btn-purple" style="flex:1;" onclick="startRunner(false, true)" title="Jalankan ulang hanya baris Excel yang statusnya GAGAL/ERROR" disabled>&#8635; Retry Failed</button>
                <button id="btn-pause-run" class="btn btn-amber" style="flex:1;" onclick="togglePauseRunner()" disabled>&#10074;&#10074; Pause</button>
                <button id="btn-stop-run" class="btn btn-danger" style="flex:1;" onclick="stopRunner()" disabled>&#9632; Stop</button>
              </div>
              <details class="adv-accordion">
                <summary>Audit Pack, Sound &amp; Quick Timer</summary>
                <div class="adv-accordion-body">
                  <div class="row" style="justify-content:space-between;flex-wrap:wrap;margin-bottom:8px;gap:6px;">
                    <label class="chk"><input type="checkbox" id="run-audit-pack" checked> Audit Pack (.zip)</label>
                    <label class="chk" title="Rekam layar 24x80 terus-menerus di setiap aksi tombol, fill, type, scroll &amp; error ke file .txt"><input type="checkbox" id="run-screen-trace"> Screen Trace (24&times;80)</label>
                    <label class="chk"><input type="checkbox" id="run-sound" checked> Alert Sound</label>
                  </div>
                  <div class="row">
                    <span style="font-size:11.5px;color:var(--muted);white-space:nowrap;">Quick Timer:</span>
                    <input type="time" id="run-schedule-time" style="width:118px;" onclick="this.showPicker && this.showPicker()" oninput="syncAllButtonStates()">
                    <button id="btn-schedule" class="btn btn-sm" style="flex:1;" onclick="toggleSchedule()" disabled>Set Timer</button>
                  </div>
                  <div id="schedule-hint" class="hint">Untuk jadwal permanen banyak workflow, gunakan sub-tab <b>Scheduler</b>.</div>
                </div>
              </details>
            </div>

            <div class="card" id="queue-card" style="display:none;">
              <div class="row" style="justify-content:space-between;">
                <h3 style="margin:0;">Batch Queue (<span id="q-count">0</span>)</h3>
                <div class="row">
                  <button id="btn-q-seq" class="btn btn-sm btn-primary" onclick="startBatchQueue(false)" disabled>&#9654; Sequential</button>
                  <button id="btn-q-par" class="btn btn-sm btn-blue" onclick="startBatchQueue(true)" title="Jalankan semua workflow paralel di sesi berbeda atau AUTO" disabled>&#9654;&#9654; Parallel</button>
                  <button id="btn-q-clr" class="btn btn-sm" onclick="batchQueue=[];renderQueue()" disabled>Clear</button>
                </div>
              </div>
              <div id="queue-list"></div>
            </div>
          </div>

          <div class="runner-right">
            <div class="stat-grid" id="run-stat-grid">
              <div class="stat-box"><label>Data Progress</label><div class="num" id="st-prog">0 / 0</div></div>
              <div class="stat-box"><label>Success</label><div class="num" style="color:var(--accent)" id="st-ok">0</div></div>
              <div class="stat-box"><label>Failed</label><div class="num" style="color:var(--red)" id="st-fail">0</div></div>
              <div class="stat-box"><label>Skipped</label><div class="num" style="color:var(--amber)" id="st-skip">0</div></div>
              <div class="stat-box"><label>ETA / Speed</label><div class="num" style="font-size:15px;color:var(--cyan)" id="st-eta">-</div></div>
            </div>
            <div class="progress-wrap" id="run-progress-wrap"><div class="progress-bar" id="st-bar"></div></div>
            <div class="step-run-card" id="run-step-progress-card" title="Progress gabungan SETUP + (LOOP x Total Baris) + END serta total step dijalankan">
              <div class="step-run-head">
                <div class="step-run-meta">
                  <span class="badge muted" id="st-step-sec">STEP</span>
                  <span>Step Progress:</span>
                  <span class="step-run-num" id="st-step-prog">0 / 0 (0%)</span>
                  <span style="opacity:.65;">&middot;</span>
                  <span>Executed: <b id="st-step-exec" style="color:var(--text);">0</b></span>
                </div>
                <span class="step-run-lbl" id="st-step-lbl">Idle</span>
              </div>
              <div class="progress-wrap" style="height:6px;"><div class="progress-bar-step" id="st-step-bar"></div></div>
            </div>
            <div class="row" style="justify-content:space-between;flex-wrap:wrap;">
              <b id="st-state" style="color:var(--muted);">Status: Ready</b>
              <div class="row">
                <button id="btn-view-trace" class="btn btn-sm" onclick="openScreenTraceModal(lastKnownTrace)" title="Putar ulang rekaman layar 24x80 setiap aksi (Screen Activity Trace)" disabled>Screen Trace</button>
                <button id="btn-copy-summary" class="btn btn-sm" onclick="copyLastSummaryText()" title="Salin teks ringkasan eksekusi terakhir (siap tempel ke body email)" disabled>Copy Summary</button>
                <button id="btn-open-excel" class="btn btn-sm" onclick="openQuickPath('excel')" disabled>Open Output</button>
                <button class="btn btn-sm" onclick="openQuickPath('audit')">Open Audit/Log</button>
                <button class="btn btn-sm btn-blue" onclick="switchTab('monitor', document.getElementById('tab-btn-monitor'))">Open Monitor</button>
              </div>
            </div>
            <div class="row" style="justify-content:space-between;flex-wrap:wrap;background:var(--surface);padding:6px 9px;border-radius:7px;border:1px solid var(--border);">
              <div class="row" style="gap:4px;">
                <button class="btn btn-sm btn-flt active" id="flt-all" onclick="setLogFilter('all', this)">All</button>
                <button class="btn btn-sm btn-flt" id="flt-err" onclick="setLogFilter('err', this)">Errors &amp; Warn</button>
                <button class="btn btn-sm btn-flt" id="flt-prog" onclick="setLogFilter('prog', this)">Progress</button>
              </div>
              <div class="row" style="flex:1;max-width:340px;">
                <input type="search" id="log-search-input" autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false" aria-autocomplete="none" data-lpignore="true" placeholder="Search log text..." oninput="renderFilteredLogs()">
                <button class="btn btn-sm" onclick="clearLogView()">Clear</button>
              </div>
            </div>
            <div id="run-logs" class="log-box">Ready. Select a workflow in configs\ and click Start or Test 1 Row...</div>
          </div>
        </div>
      </div>

      <!-- SUB-TAB 1B: MULTI-JOB RUNNER -->
      <div id="run-sub-multijob" class="run-subpane scroll-pad">
        <div class="card" style="max-width:1280px;width:100%;margin:0 auto;">
          <div class="row" style="justify-content:space-between;flex-wrap:wrap;gap:8px;">
            <div>
              <h3 style="margin:0;">Multi-Job Runner</h3>
              <div class="hint">Jalankan beberapa config sekaligus (berurutan pada 1 sesi atau paralel di sesi berbeda). Anda bisa override mode ke <b>None</b> atau ganti file Excel langsung per baris.</div>
            </div>
            <div class="row" style="gap:6px;">
              <button class="btn btn-sm" onclick="refreshConfigList().then(renderMultiJobRows)">Refresh Workflows</button>
              <button class="btn btn-sm btn-primary" onclick="addMultiJobRow()">+ Add Workflow</button>
            </div>
          </div>
          <div id="mj-rows-wrap" class="mt-8"></div>
          <div class="row mt-12" style="justify-content:space-between;flex-wrap:wrap;gap:8px;padding-top:10px;border-top:1px solid var(--border-soft);">
            <span class="hint" style="margin:0;"><b>Run Sequential</b>: jalan 1 per 1 di sesi yang sama. <b>Run Parallel</b>: jalan bersamaan di sesi berbeda (misal Sesi B &amp; Sesi C).</span>
            <div class="row" style="gap:6px;">
              <button id="btn-mj-seq" class="btn btn-blue" onclick="launchMultiJobs(false)" disabled>&#9654; Run Sequential</button>
              <button id="btn-mj-par" class="btn btn-primary" onclick="launchMultiJobs(true)" disabled>&#9654;&#9654; Run Parallel</button>
            </div>
          </div>
        </div>
      </div>

      <!-- SUB-TAB 1C: MULTI-SCHEDULER -->
      <div id="run-sub-scheduler" class="run-subpane scroll-pad">
        <div class="card" style="max-width:1280px;width:100%;margin:0 auto;">
          <div class="row" style="justify-content:space-between;flex-wrap:wrap;gap:8px;">
            <div>
              <h3 style="margin:0;">Multi-Scheduler</h3>
              <div class="hint">Jadwal berjalan otomatis di background server lokal &amp; tersimpan permanen di <code>logs\schedules.json</code>. Mendukung banyak jadwal dan banyak config per jadwal.</div>
            </div>
            <div class="row" style="gap:6px;">
              <button class="btn btn-sm" onclick="loadSchedulesUI()">Refresh</button>
              <button class="btn btn-sm btn-primary" onclick="openScheduleModal(null)">+ New Schedule</button>
            </div>
          </div>
          <div style="overflow-x:auto;margin-top:10px;">
            <table style="width:100%;border-collapse:collapse;font-size:12px;">
              <thead>
                <tr>
                  <th style="text-align:left;padding:8px;border-bottom:1px solid var(--border);color:var(--muted);">Schedule &amp; Configs</th>
                  <th style="text-align:left;padding:8px;border-bottom:1px solid var(--border);color:var(--muted);width:190px;">Timing / Next Run</th>
                  <th style="text-align:left;padding:8px;border-bottom:1px solid var(--border);color:var(--muted);width:260px;">Last Status</th>
                  <th style="text-align:left;padding:8px;border-bottom:1px solid var(--border);color:var(--muted);width:195px;">Actions</th>
                </tr>
              </thead>
              <tbody id="sch-tbody"></tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  </div>

  <!-- ================= TAB 2: VISUAL DESIGNER (v20.4 CLEAN DYNAMIC) ================= -->
  <div id="view-designer" class="view">
    <div class="designer-wrap">
      <!-- ROW 1: CLEAN FILE BAR (Workflow + New + Save + ⋯ Advanced Menu | Dynamic Right Play Status) -->
      <div class="des-file-bar">
        <div class="des-file-left">
          <select id="mod-file-select" style="width:225px;" onchange="onModFileSelectChange(this.value)" title="Pilih file workflow aktif di folder configs\"></select>
          <input type="hidden" id="mod-name-input" value="">
          <span id="target-file-pill" style="display:none;">-</span>
          <button id="btn-new-mod" class="btn btn-sm btn-primary" onclick="newConfigInDesigner()" title="Buat file workflow baru">+ New</button>
          <button id="btn-save-mod" class="btn btn-sm btn-blue" onclick="saveModuleToDisk()" title="Simpan workflow ke folder configs\ (Ctrl+S)" disabled>Save</button>
          <span id="mod-dirty-badge" class="badge warn" style="display:none;">Unsaved</span>
          <div class="dd-wrap">
            <button class="btn btn-sm" id="btn-mod-more" onclick="event.stopPropagation();toggleMoreMenu()" title="Menu lanjutan workflow (Rename, Undo/Redo, History, Tables, Export/Import ZIP, Delete)">&#8943;</button>
            <div id="mod-more-menu" class="dd-menu" style="left:0;right:auto;min-width:195px;">
              <button class="dd-item" onclick="closeMoreMenu();promptRenameWorkflow()" title="Ganti nama file workflow aktif">&#9998; Rename Workflow...</button>
              <button id="btn-undo" class="dd-item" onclick="closeMoreMenu();undoDesigner()" title="Batalkan perubahan terakhir (Ctrl+Z)" disabled>&#8630; Undo</button>
              <button id="btn-redo" class="dd-item" onclick="closeMoreMenu();redoDesigner()" title="Ulangi perubahan yang dibatalkan (Ctrl+Y)" disabled>&#8631; Redo</button>
              <button id="btn-cfg-history" class="dd-item" onclick="closeMoreMenu();openConfigHistoryModal()" title="Buka riwayat versi config &amp; 1-klik rollback">&#128340; Version History</button>
              <hr style="border-color:var(--border-soft);margin:3px 0;">
              <button id="dd-item-tables" class="dd-item" onclick="closeMoreMenu();selectSection('tables')" title="Buka konfigurasi tabel referensi [TABLE]">&#9783; Reference Tables ([TABLE])</button>
              <button id="dd-item-loop" class="dd-item" style="display:none;" onclick="closeMoreMenu();selectSection('loop')" title="Buka blok [LOOP]">&#8635; Open [LOOP] Block</button>
              <button id="btn-menu-excel-tpl" class="dd-item" onclick="closeMoreMenu();generateExcelTemplateFromDesigner()" title="Buat file template Excel otomatis dari variabel config">&#128196; Excel Template</button>
              <button class="dd-item" onclick="closeMoreMenu();exportPackageZip()" title="Ekspor config dan tabel referensi menjadi paket ZIP">&#128230; Export .zip</button>
              <button class="dd-item" onclick="closeMoreMenu();importPackageZip()" title="Impor paket ZIP workflow">&#128229; Import .zip</button>
              <button id="btn-toggle-right" class="dd-item" onclick="closeMoreMenu();toggleRightDrawer()" title="Tampilkan atau sembunyikan panel kanan Screen Picker">&#9703; Toggle 5250 Panel</button>
              <hr style="border-color:var(--border-soft);margin:3px 0;">
              <button id="btn-del-mod" class="dd-item danger" onclick="closeMoreMenu();deleteCurrentConfigFile()" title="Hapus file config aktif dari folder configs\" disabled>&#128465; Delete Workflow</button>
            </div>
          </div>
          <button id="btn-top-cmdk" type="button" class="top-cmdk-trigger" onclick="openCmdK()" title="Cari cepat semua pengaturan (termasuk Alert Sound, Trace, Skip), aksi, langkah, dan modul (Ctrl+K)"><span>&#128269; Search settings, features, steps...</span><span class="cmdk-kbd">Ctrl+K</span></button>
        </div>

        <!-- DYNAMIC RIGHT PLAY STATUS BAR (Hidden when idle or in Debug Workbench; shows ONLY relevant controls!) -->
        <div id="bottom-debug-bar" class="des-play-bar" style="display:none;">
          <div class="play-bar-info">
            <span class="badge" id="dbg-state-badge">DEBUG IDLE</span>
            <span id="dbg-last-line" title="Status eksekusi Play terakhir">Ready.</span>
          </div>
          <div class="play-bar-btns">
            <button class="btn btn-sm btn-primary" id="btn-dbg-continue" style="display:none;" onclick="sendDebugAction('continue')" disabled title="Lanjut hingga Breakpoint berikutnya">&#9654; Continue</button>
            <button class="btn btn-sm btn-blue" id="btn-dbg-step" style="display:none;" onclick="sendDebugAction('step')" disabled title="Jalankan 1 langkah">&#9197; Step Over</button>
            <button class="btn btn-sm btn-amber" id="btn-dbg-pause" style="display:none;" onclick="togglePauseRunner(activeDebugJobId)" disabled title="Jeda atau lanjutkan proses Play">&#10074;&#10074; Pause</button>
            <button class="btn btn-sm btn-danger" id="btn-dbg-stop" style="display:none;" onclick="stopRunner(activeDebugJobId)" disabled title="Hentikan proses Play yang sedang berjalan">&#9632; Stop</button>
            <button class="btn btn-sm" id="btn-dbg-log-toggle" onclick="toggleDebugLogDrawer()" title="Buka atau tutup log eksekusi Play">Log</button>
            <button class="btn btn-sm btn-purple" id="btn-dbg-vars" onclick="openDebugVarsModal()" title="Lihat nilai variabel hasil eksekusi">Vars (0)</button>
            <button class="btn btn-sm" id="btn-dbg-reset-vars" style="display:none;" onclick="resetDebugSessionVars()" disabled title="Kosongkan memori variabel sesi debug">Reset Vars</button>
            <button class="btn btn-sm" onclick="closeBottomDebugBar()" title="Tutup status bar Play">&#10005;</button>
          </div>
        </div>
      </div>

      <!-- COLLAPSIBLE FULL-WIDTH PLAY LOG DRAWER (Directly below Row 1 when Log is clicked) -->
      <div id="dbg-log-drawer" class="des-log-drawer" style="display:none;"></div>

      <!-- ROW 2: FOCUSED HORIZONTAL FLOW NAV ([SETUP] · [LOOP] · [END] ONLY!) -->
      <div id="des-subnav-bar" class="des-subnav-bar">
        <div class="des-sec-tabs" id="des-sec-tabs">
          <button class="des-sec-tab active" data-sec="setup" onclick="selectSection('setup')" title="Dijalankan 1x di awal proses (mis. login AS/400 &amp; masuk menu)">[SETUP] <span class="sec-cnt" id="cnt-setup">0</span></button>
          <button class="des-sec-tab" id="sec-tab-loop" data-sec="loop" onclick="selectSection('loop')" title="Dijalankan berulang untuk setiap baris data Excel/CSV">[LOOP] <span class="sec-cnt" id="cnt-loop">0</span></button>
          <button class="des-sec-tab" data-sec="end" onclick="selectSection('end')" title="Dijalankan 1x di akhir proses (mis. laporan atau logout)">[END] <span class="sec-cnt" id="cnt-end">0</span></button>
          <button class="des-sec-tab" id="sec-item-on_error" data-sec="on_error" style="display:none;" onclick="selectSection('on_error')" title="Blok legacy [ON_ERROR] — hanya tampil bila config memiliki langkah error">[ON_ERROR] <span class="sec-cnt" id="cnt-on_error">0</span></button>
          <span class="des-sec-tab active" id="sec-active-sub-pill" style="display:none;cursor:default;" title="Blok Subflow aktif saat ini"></span>
        </div>

        <div class="row" style="gap:6px;">
          <div class="row" id="table-add-bar" style="display:none;">
            <button class="btn btn-sm btn-primary" onclick="addTableSpec()">+ Add Reference Table</button>
          </div>
        </div>
      </div>

      <!-- ===== WORKSPACE A: 2-PANE CLEAN VISUAL DESIGNER (ZERO LEFT ACTION BAR!) ===== -->
      <div id="designer-design-body" class="designer-body">
        <div class="canvas-shell">
          <div class="canvas-sticky-head" id="canvas-var-head" style="display:none;padding:7px 14px;gap:6px;">
            <span id="sec-title" style="display:none;">[SETUP]</span>
            <div class="row" id="step-add-bar" style="display:none;justify-content:space-between;gap:8px;width:100%;">
              <input type="search" id="step-search-input" autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false" aria-autocomplete="none" data-lpignore="true" style="flex:1;min-width:140px;padding:5px 10px;font-size:12px;" placeholder="Filter steps..." title="Saring kartu langkah berdasarkan teks, label, variabel, atau perintah" oninput="onStepSearchInput(this.value)">
              <div class="row" style="gap:6px;flex-shrink:0;">
                <button class="btn btn-sm btn-hide-off" id="btn-hide-disabled" style="display:none;" onclick="toggleHideDisabledSteps()" title="Sembunyikan atau tampilkan kartu langkah yang dinonaktifkan (OFF)">Hide OFF (0)</button>
                <button class="btn btn-sm btn-chips-toggle" id="btn-var-chips" onclick="toggleChipsCollapse()" title="Tampilkan atau sembunyikan daftar variabel [VAR] (atau ketik [ di input mana saja)">[VAR] Chips</button>
                <div class="dd-wrap">
                  <button class="btn btn-sm" id="btn-sec-more" onclick="event.stopPropagation();toggleSecToolsMenu()" title="Opsi blok langkah (Select All, Compact, Save as Snippet, Paste)">&#8943;</button>
                  <div id="sec-tools-menu" class="dd-menu" style="right:0;left:auto;min-width:175px;">
                    <button class="dd-item" id="btn-sel-all-steps" onclick="closeSecToolsMenu();toggleSelectAllSteps()" title="Pilih atau batal pilih semua kartu langkah">Select All</button>
                    <button class="dd-item" id="btn-paste-steps" onclick="closeSecToolsMenu();pasteClipboardSteps()" style="display:none;" title="Tempel langkah dari clipboard (Ctrl+V)">Paste (0)</button>
                    <button class="dd-item" id="btn-compact-cards" onclick="closeSecToolsMenu();toggleCompactCards()" title="Ringkas semua kartu jadi 1 baris atau buka detail">Compact</button>
                    <hr style="border-color:var(--border-soft);margin:3px 0;">
                    <button class="dd-item" onclick="closeSecToolsMenu();saveActiveBlockAsSnippet()" title="Simpan blok aktif menjadi snippet">&#128190; Save as Snippet</button>
                  </div>
                </div>
              </div>
            </div>
            <div id="var-chips-wrap" style="display:none;">
              <div id="var-chips" class="chips-bar" style="display:flex;flex-wrap:wrap;gap:5px;padding:7px;background:var(--panel);border:1px solid var(--border);border-radius:7px;max-height:74px;overflow-y:auto;"></div>
            </div>
          </div>

          <div class="canvas-col">
            <div id="bulk-action-bar" class="bulk-bar">
              <div class="row" style="gap:5px;flex-wrap:wrap;flex:1;min-width:0;">
                <span id="bulk-count-lbl" class="bulk-count">0 selected</span>
                <button id="btn-bulk-sel-all" class="btn btn-sm" onclick="toggleSelectAllSteps()" title="Pilih atau batal pilih semua kartu langkah di blok aktif">Select All</button>
                <button class="btn btn-sm btn-primary" onclick="runSelectedStepsInDesigner()" title="Jalankan seluruh kartu yang diblok secara berurutan">&#9654; Run</button>
                <button class="btn btn-sm" onclick="copySelectedSteps()" title="Salin semua kartu terpilih (Ctrl+C)">Copy</button>
                <button class="btn btn-sm" onclick="duplicateSelectedSteps()" title="Gandakan seluruh kartu terpilih">Dup</button>
                <button class="btn btn-sm" onclick="toggleSelectedStepsEnabled()" title="Aktifkan atau matikan sementara semua kartu terpilih">ON/OFF</button>
                <button class="btn btn-sm" onclick="moveSelectedStepsToNumber()" title="Pindahkan blok kartu terpilih ke nomor urut tertentu">Move #</button>
                <button class="btn btn-sm btn-danger" onclick="deleteSelectedSteps()" title="Hapus seluruh kartu terpilih (Delete)">Delete</button>
              </div>
              <button id="btn-bulk-cancel" class="btn btn-sm btn-amber" style="flex-shrink:0;" onclick="clearStepSelection()" title="Batalkan semua pilihan kartu sekaligus (Esc)">&#10005; Cancel</button>
            </div>
            <div id="editor-area"></div>
          </div>

          <!-- DYNAMIC LIVE DATA PREVIEW STRIP (BY-CLICK ONLY VIA LEFT RAIL 'Data Preview' BUTTON!) -->
          <div id="live-excel-strip" class="excel-strip collapsed" style="display:none;">
            <div class="excel-strip-hdr" onclick="toggleLiveExcelStrip()" title="Klik untuk melipat atau membuka detail pratinjau 5 baris data Excel/CSV">
              <div class="excel-strip-left">
                <button class="btn btn-sm" id="btn-excel-strip-toggle" style="padding:2px 7px;flex-shrink:0;" onclick="event.stopPropagation();toggleLiveExcelStrip()" title="Lipat atau buka detail Live Data Preview">&#9662;</button>
                <span style="font-weight:700;font-size:11.5px;color:var(--accent);white-space:nowrap;flex-shrink:0;">Live Data Preview</span>
                <span class="badge" id="excel-strip-meta" style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;min-width:0;">No data source</span>
              </div>
              <div class="excel-strip-actions" onclick="event.stopPropagation()">
                <button class="btn btn-sm" onclick="loadLiveExcelStrip(true, true)" title="Muat ulang 5 baris pertama dari file Excel/CSV">Refresh</button>
                <button class="btn btn-sm btn-primary" onclick="testRow1FromStrip()" title="Jalankan uji coba cepat 1 baris pertama data">&#9654; Test Row #1</button>
                <button class="btn btn-sm" id="btn-excel-strip-close" onclick="closeDataPreviewPanel()" title="Tutup panel Live Data Preview">&#10005;</button>
              </div>
            </div>
            <div class="excel-strip-body">
              <div class="excel-strip-hint">Drag [COLUMN] chip onto any 5250 field, or click a chip to insert into the active input.</div>
              <div class="excel-strip-chips" id="excel-strip-chips"></div>
              <div class="excel-strip-tbl" id="excel-strip-tbl"></div>
            </div>
          </div>
        </div>

        <div id="resizer-right" class="h-resizer" title="Tarik kiri/kanan untuk ubah lebar panel 5250 (klik ganda = reset)"></div>
        <div id="right-drawer">
          <div style="display:flex;border-bottom:1px solid var(--border);align-items:center;">
            <button id="rtab-picker" class="right-tab active" style="flex:1;padding:8px;text-align:center;cursor:pointer;font-weight:600;color:var(--accent);border:none;border-bottom:2px solid var(--accent);background:var(--surface);" onclick="switchRightPane('picker', this)">Screen Picker 5250</button>
            <button id="rtab-preview" class="right-tab" style="flex:1;padding:8px;text-align:center;cursor:pointer;font-weight:600;color:var(--muted);border:none;background:transparent;" onclick="switchRightPane('preview', this)">Script (.txt)</button>
          </div>

          <div id="pane-picker">
            <div class="row" style="flex-wrap:wrap;gap:6px;">
              <select id="pick-session" style="width:144px;" onchange="onPickSessionChange()" title="Pilih sesi 5250 aktif (PCOMM / IBM ACS)"><option value="A">Session A</option><option value="B">Session B</option><option value="C">Session C</option><option value="D">Session D</option><option value="E">Session E</option><option value="F">Session F</option></select>
              <button id="btn-grab-screen" class="btn btn-primary" style="flex:1;min-width:90px;" onclick="grabLiveScreen()" title="Ambil tampilan layar &amp; field terbaru dari PCOMM atau IBM ACS">Capture</button>
              <button id="btn-launch-ws" class="btn btn-sm btn-blue" onclick="launchWsFromPicker()" title="Buka profil emulator PCOMM (.ws) atau IBM ACS (.hod) dan hubungkan langsung ke Screen Picker">Launch .ws/.hod</button>
              <button id="btn-picker-opts" class="btn btn-sm" onclick="togglePickerOptionsDrawer()" title="Tampilkan opsi lanjutan Screen Picker (Scan Fields, Zoom, Arah Field, Warna 5250, Expand)">&#9881;</button>
            </div>

            <div class="term-bar">
              <div class="row" style="gap:6px;flex-wrap:wrap;">
                <div id="picker-mode-switch" class="seg-switch" title="Pick Mode: blok teks untuk bikin langkah RPA | Control Mode: klik &amp; ketik langsung ke emulator AS/400">
                  <button id="btn-pick-mode" class="seg-btn active" onclick="setPickerInteractMode('pick')">&#9998; Pick</button>
                  <button id="btn-ctrl-mode" class="seg-btn" onclick="setPickerInteractMode('control')">&#9000; Control</button>
                </div>
                <button id="btn-term-record" class="btn btn-sm btn-rec" onclick="toggleTermRecord()" title="1-klik masuk Clean Smart Record Mode (bebas tombol manual, F1-F24 penuh, Smart Subfile fill_row + Marking)">&#9679; Record</button>
              </div>
              <div class="row" style="gap:6px;">
                <span style="font-size:11px;color:var(--muted);">Target: <b id="picker-target-lbl" style="color:var(--accent)">Root Block</b></span>
                <button class="btn btn-sm" style="padding:2px 6px;font-size:10px;" onclick="clearPickerTarget()" title="Kembalikan target penambahan ke Root Block">Reset</button>
              </div>
            </div>

            <!-- COLLAPSIBLE EXTRA PICKER OPTIONS -->
            <div id="picker-extra-opts" class="picker-extra-opts">
              <div class="row" style="justify-content:space-between;flex-wrap:wrap;gap:6px;">
                <div class="row" style="gap:5px;">
                  <button id="btn-scan-screen" class="btn btn-sm btn-purple" onclick="scanAllScreenFields()" title="Pindai seluruh pasangan label &amp; kotak input pada layar">Scan Fields</button>
                  <button id="btn-pick-expand" class="btn btn-sm" onclick="togglePickerFullscreen()" title="Perbesar layar Screen Picker (cocok untuk 27x132)">&#9974; Expand</button>
                </div>
                <div class="row" style="gap:3px;" title="Perkecil / Perbesar teks layar 5250">
                  <button class="btn btn-sm" style="padding:3px 7px;" onclick="adjustPickerZoom(-1)">A-</button>
                  <span id="pick-zoom-lbl" style="font-size:10.5px;color:var(--muted);min-width:34px;text-align:center;">100%</span>
                  <button class="btn btn-sm" style="padding:3px 7px;" onclick="adjustPickerZoom(1)">A+</button>
                </div>
              </div>
              <div class="row" style="justify-content:space-between;flex-wrap:wrap;gap:6px;">
                <div class="row" style="gap:6px;">
                  <span style="font-size:11px;font-weight:600;color:var(--muted);">Field Dir:</span>
                  <div class="seg-switch" id="picker-dir-switch" title="Pilih arah pencarian field relatif dari label pada baris yang sama">
                    <button class="seg-btn active" data-pdir="" onclick="setPickerDirMode('')">Auto</button>
                    <button class="seg-btn" data-pdir="right" onclick="setPickerDirMode('right')">Right</button>
                    <button class="seg-btn" data-pdir="left" onclick="setPickerDirMode('left')">Left</button>
                    <button class="seg-btn" data-pdir="below" onclick="setPickerDirMode('below')">Below</button>
                  </div>
                </div>
                <div class="row" style="gap:8px;flex-wrap:wrap;">
                  <label class="chk" style="margin:0;font-size:11px;" title="Tampilkan warna asli 5250 pada layar Picker"><input type="checkbox" id="chk-term-color" onchange="onTermColorToggle()"> 5250 Color</label>
                  <label class="chk" style="margin:0;font-size:11px;"><input type="checkbox" id="chk-show-underlines" checked onchange="renderScreenGrid()"> Fields (<span id="pick-field-count">0</span>)</label>
                  <label class="chk" style="margin:0;font-size:11px;" title="Pratinjau langkah mark: aktif pada layar 5250"><input type="checkbox" id="chk-preview-marks" checked onchange="renderScreenGrid()"> Marks (<span id="pick-mark-count">0</span>)</label>
                </div>
              </div>
            </div>

            <!-- v22.7 CLEAN LIVE SMART RECORDER HUD (VISIBLE ONLY WHEN RECORDING) -->
            <div id="rec-hud-bar" class="rec-hud-bar">
              <div class="rec-hud-row">
                <div class="row" style="gap:5px;flex-wrap:wrap;">
                  <span id="rec-hud-badge" class="rec-hud-pill">&#9679; REC (0 steps)</span>
                  <button id="btn-rec-pause" class="btn btn-sm" onclick="toggleTermRecordPause()" title="Jeda rekaman sementara (tetap bisa klik/navigasi layar AS/400 tanpa merekam langkah)">&#10074;&#10074; Pause</button>
                  <select id="rec-fill-mode" style="width:128px;padding:2px 6px;font-size:11px;" title="Smart Auto: Form -> fill:, Subfile -> fill_row: + scroll=auto | Force fill_row: paksa semua input jadi fill_row: + scroll=auto" onchange="onRecFillModeChange(this.value)">
                    <option value="auto">Smart Fill Auto</option>
                    <option value="force_fill_row">Force fill_row</option>
                  </select>
                  <select id="rec-mark-mode" style="width:118px;padding:2px 6px;font-size:11px;" title="Pasang Auto-Mark pada field yang diketik (otomatis kembali ke Off setelah pindah layar ENTER/F-key)" onchange="onRecMarkModeChange(this.value)">
                    <option value="off">Mark: Off</option>
                    <option value="after">Mark: After</option>
                    <option value="before_after">Mark: B/A</option>
                  </select>
                  <label class="chk" style="margin:0;font-size:11px;" title="Otomatis menyisipkan wait_text saat layar berpindah"><input type="checkbox" id="chk-rec-autowait" checked> Auto-Wait</label>
                </div>
                <div class="row" style="gap:4px;">
                  <button class="btn btn-sm" onclick="undoLastRecordedStep()" title="Batalkan langkah terakhir yang terekam">Undo</button>
                  <button class="btn btn-sm btn-danger" onclick="toggleTermRecord()" title="Selesai merekam">&#9632; Stop</button>
                </div>
              </div>
              <div class="rec-hud-row">
                <div class="row" style="gap:4px;flex-wrap:wrap;">
                  <button class="btn btn-sm btn-primary" onclick="quickInsertSnapProof()" title="Sisipkan snap: untuk tangkap bukti layar">Capture</button>
                  <button class="btn btn-sm" onclick="quickInsertDumpScreen()" title="Sisipkan dump: untuk simpan teks layar 24x80 ke file">Dump</button>
                  <button class="btn btn-sm btn-purple" onclick="openSubfileMapperModal()" title="Rekam baca tabel subfile (read_subfile:)">Subfile Read</button>
                  <button class="btn btn-sm" onclick="quickInsertWaitScreen()" title="Sisipkan wait_text judul layar saat ini">Wait Screen</button>
                  <button class="btn btn-sm" onclick="quickInsertReadLine24()" title="Sisipkan read: kode pesan/error baris 24">Line 24</button>
                  <button id="btn-rec-mark-area" class="btn btn-sm" onclick="toggleRecMarkAreaPick()" title="One-Shot Mark Area: klik lalu drag 1x teks/area read-only di layar untuk menandai merah, otomatis kembali ke Record Mode">Mark Area</button>
                </div>
                <div class="row" style="gap:4px;">
                  <select id="rec-bind-var-sel" style="width:126px;padding:2px 6px;font-size:11px;" title="Ganti nilai ketikan terakhir menjadi variabel [VAR]" onchange="bindLastRecordedStepToVar(this.value);this.value='';"><option value="">Bind [VAR]...</option></select>
                </div>
              </div>
            </div>

            <!-- ONE-SHOT MARK AREA BANNER (VISIBLE ONLY WHILE PICKING MARK IN RECORD MODE) -->
            <div id="rec-mark-banner" class="rec-mark-banner">
              <span>&#9678; Mark Area Mode: Drag 1&times; teks atau area di layar 5250 untuk menandai merah (Esc = batal)</span>
              <button class="btn btn-sm" style="padding:1px 7px;font-size:10.5px;" onclick="toggleRecMarkAreaPick(false)">Cancel</button>
            </div>

            <div id="screen-grid" tabindex="0">Click "Capture" to read the 5250 screen (PCOMM / IBM ACS)...</div>
            <div class="v-resizer" data-vtarget="screen-grid" data-vmin="110" data-vmax="720" title="Tarik naik/turun untuk ubah tinggi layar 5250"></div>

            <!-- v22.7 LIVE LAST-RECORDED STEP STRIP + 1-CLICK MARK / CONVERT -->
            <div id="rec-last-step-bar" class="rec-last-step-bar"></div>

            <!-- CONTEXT-AWARE FLOATING QUICK ACTION BAR -->
            <div id="picker-float-bar" class="picker-float-bar"></div>

            <!-- INTERACTIVE 5250 KEYPAD (VISIBLE IN CONTROL & RECORD MODE; F1-F24 ALWAYS OPEN IN RECORD MODE) -->
            <div id="term-keypad" class="term-keypad">
              <div class="row" style="justify-content:space-between;gap:6px;flex-wrap:wrap;">
                <span id="term-status-lbl" style="font-family:Consolas,monospace;font-size:11px;color:var(--accent);">Control Mode: Click screen &amp; type directly on keyboard.</span>
                <span id="term-oia-badge" class="badge" style="font-size:10px;padding:1px 6px;">OIA READY</span>
              </div>
              <div class="term-key-row">
                <button class="kbtn k-act" onclick="termSendKey('ENTER')">ENTER</button>
                <button class="kbtn" onclick="termSendKey('TAB')">TAB</button>
                <button class="kbtn" onclick="termSendKey('BACKTAB')">S-TAB</button>
                <button class="kbtn" onclick="termSendKey('FIELDEXIT')">FLDEXT</button>
                <button class="kbtn" onclick="termSendKey('NEWLINE')" title="5250 NewLine (pindah baris input)">NL</button>
                <button class="kbtn" onclick="termSendKey('HOME')">HOME</button>
                <button class="kbtn" onclick="termSendKey('END')">END</button>
                <button class="kbtn k-warn" onclick="termSendKey('RESET')">RESET</button>
                <button class="kbtn" onclick="termSendKey('ERASEFIELD')">ERASE</button>
                <button class="kbtn" onclick="termSendKey('PAGEUP')">PgUp</button>
                <button class="kbtn" onclick="termSendKey('PAGEDOWN')">PgDn</button>
                <button class="kbtn" onclick="termSendKey('LEFT')" title="Panah Kiri">&larr;</button>
                <button class="kbtn" onclick="termSendKey('UP')" title="Panah Atas">&uarr;</button>
                <button class="kbtn" onclick="termSendKey('DOWN')" title="Panah Bawah">&darr;</button>
                <button class="kbtn" onclick="termSendKey('RIGHT')" title="Panah Kanan">&rarr;</button>
                <button class="kbtn" onclick="termRefresh(false)" title="Refresh layar 5250">&#8635;</button>
                <button class="kbtn" id="btn-f13-toggle" onclick="toggleF13Row()">F13-24</button>
              </div>
              <div class="term-key-row">
                <button class="kbtn" onclick="termSendKey('F1')">F1</button><button class="kbtn" onclick="termSendKey('F2')">F2</button><button class="kbtn" onclick="termSendKey('F3')">F3</button><button class="kbtn" onclick="termSendKey('F4')">F4</button><button class="kbtn" onclick="termSendKey('F5')">F5</button><button class="kbtn" onclick="termSendKey('F6')">F6</button><button class="kbtn" onclick="termSendKey('F7')">F7</button><button class="kbtn" onclick="termSendKey('F8')">F8</button><button class="kbtn" onclick="termSendKey('F9')">F9</button><button class="kbtn" onclick="termSendKey('F10')">F10</button><button class="kbtn" onclick="termSendKey('F11')">F11</button><button class="kbtn" onclick="termSendKey('F12')">F12</button>
              </div>
              <div id="term-f13-row" class="term-key-row" style="display:none;">
                <button class="kbtn" onclick="termSendKey('F13')">F13</button><button class="kbtn" onclick="termSendKey('F14')">F14</button><button class="kbtn" onclick="termSendKey('F15')">F15</button><button class="kbtn" onclick="termSendKey('F16')">F16</button><button class="kbtn" onclick="termSendKey('F17')">F17</button><button class="kbtn" onclick="termSendKey('F18')">F18</button><button class="kbtn" onclick="termSendKey('F19')">F19</button><button class="kbtn" onclick="termSendKey('F20')">F20</button><button class="kbtn" onclick="termSendKey('F21')">F21</button><button class="kbtn" onclick="termSendKey('F22')">F22</button><button class="kbtn" onclick="termSendKey('F23')">F23</button><button class="kbtn" onclick="termSendKey('F24')">F24</button>
              </div>
            </div>

            <div id="pick-hover-bar" style="font-family:Consolas,monospace;font-size:11px;color:var(--muted);background:var(--panel);border:1px solid var(--border-soft);border-radius:5px;padding:5px 8px;min-height:24px;line-height:1.35;word-break:break-word;">Info: Blok teks atau klik kotak field pada layar 5250.</div>
            <div id="picker-manual-card" class="card" style="padding:9px;">
              <div class="row" style="justify-content:space-between;align-items:flex-start;">
                <div style="min-width:0;flex:1;">
                  <div style="font-size:11.5px;">Coord: <b id="pick-coord" style="color:var(--accent)">-</b></div>
                  <div style="font-size:11.5px;margin-top:2px;">Text: <b id="pick-text" style="color:var(--text);white-space:pre-wrap;font-family:Consolas,monospace;">-</b> <span id="pick-cand-badge" style="font-size:11px;color:var(--accent);"></span></div>
                </div>
                <div class="row" style="gap:4px;">
                  <button class="btn btn-sm" style="padding:2px 7px;font-size:10.5px;" onclick="togglePickerActionsBox()">Toggle</button>
                </div>
              </div>
              <div id="picker-actions-body" data-picker-btns="1">
                <div class="picker-act-tabs">
                  <button class="picker-act-tab active" data-pact="all" onclick="switchPickerActionTab('all')" title="Tampilkan semua tombol aksi Screen Picker">All</button>
                  <button class="picker-act-tab" data-pact="input" onclick="switchPickerActionTab('input')" title="Saring hanya tombol Input">Input</button>
                  <button class="picker-act-tab" data-pact="read" onclick="switchPickerActionTab('read')" title="Saring hanya tombol Read &amp; Flow">Read &amp; Flow</button>
                  <button class="picker-act-tab" data-pact="cursor" onclick="switchPickerActionTab('cursor')" title="Saring hanya tombol Cursor">Cursor</button>
                  <button class="picker-act-tab" data-pact="mark" onclick="switchPickerActionTab('mark')" title="Saring hanya tombol Red Mark">Red Mark</button>
                </div>
                <div class="picker-act-pane active" id="pact-input">
                  <div class="grid-3">
                    <button class="btn btn-sm btn-primary" onclick="applyPicked('fill')" title="Input · By Label: otomatis deteksi semua slot field di dekat label (baris sama)">+ Input · Label</button>
                    <button class="btn btn-sm btn-amber" onclick="applyPicked('fill_at')" title="Input · Coordinate: isi langsung pada koordinat (Baris, Kolom) yang diblok">+ Input · Coord</button>
                    <button class="btn btn-sm" onclick="applyPicked('fill_row')" title="Input · Subfile Row: cari baris subfile dari 1 bentang teks (Auto-Scroll &amp; Auto-Mark Before/After)">+ Input · Subfile</button>
                    <button class="btn btn-sm" onclick="applyPicked('type_at')" title="Ketik langsung di koordinat (Baris, Kolom) tanpa EraseEOF">+ Type · Coord</button>
                    <button class="btn btn-sm" onclick="applyPicked('focus')" title="Cursor · By Label: arahkan kursor ke field di dekat label tanpa menghapus isi">+ Cursor · Label</button>
                    <button class="btn btn-sm" onclick="insertPickedToInput(false)" title="Sisipkan teks hasil blok ke input terakhir aktif">Insert Text</button>
                  </div>
                </div>
                <div class="picker-act-pane active" id="pact-read">
                  <div class="grid-3">
                    <button class="btn btn-sm" onclick="applyPicked('read')" title="Read Screen · Coordinate: baca teks pada koordinat (Baris, Kolom, Panjang) ke variabel">+ Read · Coord</button>
                    <button class="btn btn-sm" onclick="applyPicked('read_near')" title="Read Screen · Near Label: baca nilai field di dekat label">+ Read · Label</button>
                    <button id="btn-pick-subfile" class="btn btn-sm btn-purple" data-screen-only="1" onclick="openSubfileMapperModal()" title="Read Screen · Subfile Table: blok baris &amp; kolom tabel di layar untuk menyusun read_subfile:">+ Subfile Table</button>
                    <button class="btn btn-sm" onclick="applyPicked('wait_text')" title="Wait · Text Appears: tunggu teks yang diblok muncul di layar">+ Wait · Text</button>
                    <button class="btn btn-sm btn-purple" onclick="applyPicked('if_exists')" title="Buat blok IF exists() dari teks yang diblok">+ If exists()</button>
                    <button class="btn btn-sm btn-blue" onclick="insertPickedToInput(true)" title="Sisipkan exists(&quot;...&quot;) ke input terakhir aktif">Insert exists()</button>
                    <button id="btn-quick-wait-scr" class="btn btn-sm" data-screen-only="1" onclick="quickInsertWaitScreen()" title="1-Klik: ambil judul layar baris 1-2 menjadi wait_text:">+ Wait Screen</button>
                    <button id="btn-quick-read-l24" class="btn btn-sm" data-screen-only="1" onclick="quickInsertReadLine24()" title="1-Klik: deteksi kode pesan/error di baris 24 menjadi read:">+ Read Line 24</button>
                  </div>
                </div>
                <div class="picker-act-pane active" id="pact-cursor">
                  <div class="grid-2">
                    <button class="btn btn-sm btn-blue" onclick="applyPicked('cursor_at')" title="Cursor · Coordinate: pindahkan kursor persis ke koordinat (Baris, Kolom)">+ Cursor · Coord</button>
                    <button class="btn btn-sm btn-blue" onclick="applyPicked('cursor_text')" title="Cursor · Find Text: cari teks di layar lalu taruh kursor tepat di atas teks itu tanpa TAB">+ Cursor · Text</button>
                  </div>
                </div>
                <div class="picker-act-pane active" id="pact-mark">
                  <div class="grid-3">
                    <button class="btn btn-sm btn-danger" onclick="applyPicked('mark_field')" title="Mark · By Label: tandai blok merah pada field input di dekat label">+ Mark · Field</button>
                    <button class="btn btn-sm btn-danger" onclick="applyPicked('mark_text')" title="Mark · By Text: tandai blok merah pada teks">+ Mark · Text</button>
                    <button class="btn btn-sm btn-danger" onclick="applyPicked('mark_coord')" title="Mark · By Coord: tandai blok merah pada koordinat">+ Mark · Coord</button>
                  </div>
                </div>
              </div>
            </div>
            <div id="scan-form-panel" class="card" style="padding:9px;display:none;">
              <div class="row" style="justify-content:space-between;margin-bottom:6px;">
                <b style="font-size:11.5px;color:var(--purple);">Detected Form Fields (<span id="scan-group-count">0</span>)</b>
                <div class="row" style="gap:4px;">
                  <button class="btn btn-sm btn-primary" onclick="insertScannedGroups()">+ Insert Selected</button>
                  <button class="btn btn-sm" onclick="document.getElementById('scan-form-panel').style.display='none'">&#10005;</button>
                </div>
              </div>
              <div id="scan-form-list" style="height:170px;min-height:80px;overflow-y:auto;"></div>
              <div class="v-resizer" data-vtarget="scan-form-list" data-vmin="80" data-vmax="460" title="Tarik naik/turun untuk ubah tinggi daftar hasil scan"></div>
            </div>
            <div id="raw-field-list-panel" class="card" style="padding:9px;display:none;">
              <div class="row" style="justify-content:space-between;margin-bottom:4px;">
                <b style="font-size:11.5px;color:var(--accent);">All Screen Input Fields (<span id="raw-field-count">0</span>)</b>
                <button class="btn btn-sm" onclick="toggleRawFieldList()">Toggle</button>
              </div>
              <div id="raw-field-list" style="height:150px;min-height:70px;overflow-y:auto;"></div>
              <div class="v-resizer" data-vtarget="raw-field-list" data-vmin="70" data-vmax="460" title="Tarik naik/turun untuk ubah tinggi daftar kotak input"></div>
            </div>
          </div>

          <div id="pane-preview" style="flex:1;overflow-y:auto;padding:10px;display:none;flex-direction:column;gap:8px;">
            <div class="row" style="justify-content:space-between;flex-wrap:wrap;">
              <span id="manual-status" class="badge">Synced</span>
              <div class="row">
                <button id="btn-apply-manual" class="btn btn-sm btn-primary" onclick="applyManualCode(false)" disabled>Apply to Visual</button>
                <button id="btn-reset-manual" class="btn btn-sm" onclick="resetManualFromVisual()" disabled>Reset</button>
                <button class="btn btn-sm" onclick="copyPreview()">Copy</button>
              </div>
            </div>
            <textarea id="code-preview" style="flex:1;min-height:380px;background:#0f172a;border:1px solid var(--border);border-radius:6px;padding:9px;font-family:Consolas,monospace;font-size:11.8px;line-height:1.45;color:#e2e8f0;resize:none;white-space:pre;overflow:auto;tab-size:4;" spellcheck="false" oninput="onManualCodeEdit()"></textarea>
          </div>
        </div>
      </div>

      <!-- ===== WORKSPACE B: v20.0 COMFORTABLE, SPACIOUS DEBUG WORKBENCH ===== -->
      <div id="designer-debug-workbench" class="dbg-wb">
        <div class="dbg-wb-toolbar">
          <div class="row" style="gap:8px;flex-wrap:wrap;">
            <button class="btn btn-primary" id="btn-wb-start" onclick="startMultiBreakpointDebug()" title="Mulai eksekusi Mode Debug dan berhenti otomatis di Breakpoint merah (●)">&#9654; Start Debug</button>
            <button class="btn btn-blue" id="btn-wb-continue" onclick="sendDebugAction('continue')" disabled title="Lanjutkan eksekusi sampai Breakpoint berikutnya (Shortcut: F5)">&#9654; Continue (F5)</button>
            <button class="btn btn-purple" id="btn-wb-step" onclick="sendDebugAction('step')" disabled title="Jalankan tepat 1 langkah berikutnya lalu berhenti lagi (Shortcut: F10)">&#9197; Step Over (F10)</button>
            <button class="btn btn-amber" id="btn-wb-pause" onclick="togglePauseRunner(activeDebugJobId)" style="display:none;" disabled title="Jeda atau lanjutkan eksekusi debug">&#10074;&#10074; Pause</button>
            <button class="btn btn-danger" id="btn-wb-stop" onclick="stopRunner(activeDebugJobId)" disabled title="Hentikan sesi debug sekarang">&#9632; Stop</button>
          </div>
          <div class="row" style="gap:8px;flex-wrap:wrap;">
            <select id="dbg-session-sel" style="width:150px;" onchange="syncAllButtonStates()" title="Pilih sesi 5250 target debug (PCOMM / IBM ACS)">
              <option value="A">Session A</option><option value="B">Session B</option><option value="C">Session C</option><option value="D">Session D</option>
              <option value="E">Session E</option><option value="F">Session F</option>
            </select>
            <select id="dbg-scope-sel" style="width:146px;" title="Cakupan Debug: Active Section = hanya blok aktif | Full (No Data) = SETUP+END tanpa Excel | Full (Row 1) = jalankan lengkap dengan baris #1 data">
              <option value="section">Active Section</option>
              <option value="full_none">Full (No Data)</option>
              <option value="full_row1" id="dbg-opt-row1">Full (Row 1)</option>
            </select>
            <button class="btn" onclick="manualRefreshDebugScreen()" title="Tarik ulang tampilan layar 5250 terbaru secara manual">&#8635; Refresh</button>
            <div class="dd-wrap">
              <button class="btn" id="btn-wb-opts" onclick="event.stopPropagation();toggleWbOptsMenu()" title="Opsi tampilan &amp; reset debug (Clear BP, Reset Vars, Zoom, Maximize)">&#8943;</button>
              <div id="wb-opts-menu" class="dd-menu" style="right:0;left:auto;min-width:185px;">
                <button id="btn-wb-clear-bp" class="dd-item" onclick="closeWbOptsMenu();clearAllBreakpoints()" disabled>Clear All Breakpoints</button>
                <button id="btn-wb-reset-vars" class="dd-item" onclick="closeWbOptsMenu();resetDebugSessionVars()" disabled>Reset Debug Variables</button>
                <hr style="border-color:var(--border-soft);margin:3px 0;">
                <button class="dd-item" onclick="closeWbOptsMenu();adjustWbScreenZoom(1)">Zoom Screen In (A+)</button>
                <button class="dd-item" onclick="closeWbOptsMenu();adjustWbScreenZoom(-1)">Zoom Screen Out (A-)</button>
                <button class="dd-item" onclick="closeWbOptsMenu();fitWbScreen24Rows()">Fit 24 Rows</button>
                <hr style="border-color:var(--border-soft);margin:3px 0;">
                <button class="dd-item" id="btn-wb-tog-steps" onclick="closeWbOptsMenu();toggleWbStepsPane()">Toggle Steps Pane</button>
                <button class="dd-item" id="btn-wb-tog-bottom" onclick="closeWbOptsMenu();toggleWbBottomPane()">Toggle Watch &amp; Log</button>
                <button class="dd-item" id="btn-wb-max-screen" onclick="closeWbOptsMenu();toggleWbScreenMaximize()">Maximize Screen</button>
              </div>
            </div>
          </div>
        </div>
        <div class="dbg-status-strip">
          <span id="wb-status-line" style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">Klik titik lingkaran kiri untuk pasang Breakpoint merah (●), lalu klik Start Debug. Shortcut: F5 = Continue, F10 = Step Over.</span>
          <span class="badge" id="wb-state-badge" style="flex-shrink:0;">DEBUG READY</span>
        </div>

        <div class="dbg-wb-split">
          <div id="dbg-wb-left-pane" class="dbg-wb-left">
            <div id="dbg-sec-pills" class="dbg-sec-pills"></div>
            <div id="dbg-step-list" class="dbg-step-list"></div>
          </div>
          <div id="resizer-dbg" class="h-resizer" title="Tarik kiri/kanan untuk ubah lebar daftar langkah &amp; layar 5250"></div>
          <div id="dbg-wb-right-pane" class="dbg-wb-right">
            <div class="row" style="justify-content:space-between;flex-wrap:wrap;gap:6px;flex-shrink:0;">
              <b style="font-size:12.5px;color:var(--text);">Live 5250 Screen <span id="wb-screen-time" style="color:var(--muted);font-weight:400;font-size:11px;">(Auto-updates on Breakpoint / Step / Play)</span></b>
              <span id="wb-zoom-lbl" style="font-size:11px;color:var(--muted);">100%</span>
            </div>
            <div id="wb-screen-box" class="dbg-screen-box">Layar 5250 akan muncul otomatis di sini saat Debug berjalan atau berhenti di Breakpoint, atau klik "Refresh"...</div>
            <div id="resizer-wb-v" class="v-resizer" data-vtarget="wb-screen-box" data-vmin="90" data-vmax="2000" title="Tarik naik/turun untuk atur tinggi layar 5250"></div>

            <div id="wb-bottom-wrap" class="dbg-bottom-wrap">
              <div class="row" style="justify-content:space-between;flex-wrap:wrap;gap:6px;flex-shrink:0;">
                <div class="row" style="gap:5px;">
                  <button id="wb-tab-vars" class="btn btn-sm btn-flt active" onclick="switchWbBottomTab('vars', this)">Watch Variables (<span id="wb-var-count">0</span>)</button>
                  <button id="wb-tab-log" class="btn btn-sm btn-flt" onclick="switchWbBottomTab('log', this)">Debug Log</button>
                </div>
                <input type="search" id="wb-var-filter" autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false" aria-autocomplete="none" data-lpignore="true" style="width:190px;padding:4px 9px;font-size:11.5px;" placeholder="Filter variables..." oninput="renderWorkbenchVars()">
              </div>
              <div id="wb-pane-vars" style="flex:1;min-height:0;overflow-y:auto;border-radius:7px;padding:6px;"></div>
              <div id="wb-pane-log" class="log-box" style="display:none;flex:1;min-height:0;"></div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>

  <!-- ================= TAB 3: MONITOR (LIVE JOBS | HISTORY) ================= -->
  <div id="view-monitor" class="view">
    <div class="mon-layout">
      <div class="stat-grid">
        <div class="stat-box"><label>Active Jobs</label><div class="num" style="color:var(--accent)" id="mon-kpi-active">0</div></div>
        <div class="stat-box"><label>While Monitoring</label><div class="num" style="color:var(--cyan)" id="mon-kpi-mon">0</div></div>
        <div class="stat-box"><label>Active Schedules</label><div class="num" style="color:var(--purple)" id="mon-kpi-sch">0</div></div>
        <div class="stat-box"><label>Total Success</label><div class="num" style="color:var(--accent)" id="mon-kpi-ok">0</div></div>
        <div class="stat-box"><label>Total Failed</label><div class="num" style="color:var(--red)" id="mon-kpi-fail">0</div></div>
      </div>

      <div class="subtab-bar">
        <button id="msub-btn-live" class="subtab-btn active" onclick="switchMonSubTab('live', this)">&#128225; Live Jobs</button>
        <button id="msub-btn-history" class="subtab-btn" onclick="switchMonSubTab('history', this)">&#128220; History</button>
      </div>

      <!-- SUB-TAB 3A: LIVE JOBS & LOG -->
      <div id="mon-sub-live" class="mon-subpane active">
        <div class="mon-grid-main" style="flex:1;">
          <div class="card">
            <div class="row" style="justify-content:space-between;flex-wrap:wrap;gap:6px;">
              <h3 style="margin:0;">Active &amp; Recent Jobs (Step + Data Progress)</h3>
              <div class="row" style="gap:5px;">
                <button class="btn btn-sm btn-blue" onclick="openScreenTraceModal('')" title="Buka Screen Activity Trace Replay Viewer (24x80 + Diff)">Screen Trace</button>
                <button class="btn btn-sm" onclick="refreshMonitorOverview()">Refresh</button>
                <button id="btn-mon-clear-done" class="btn btn-sm" onclick="clearFinishedJobs()" disabled>Clear Done</button>
                <button id="btn-mon-stop-all" class="btn btn-sm btn-danger" onclick="stopAllJobs()" disabled>&#9632; Stop All</button>
              </div>
            </div>
            <div id="mon-jobs-list" class="mt-6">
              <div class="hint" style="padding:18px;text-align:center;">Belum ada job berjalan. Jalankan 1 atau banyak config dari tab <b>1. Run</b>.</div>
            </div>
          </div>

          <div class="card" style="display:flex;flex-direction:column;">
            <div class="row" style="justify-content:space-between;flex-wrap:wrap;gap:6px;margin-bottom:6px;">
              <h3 style="margin:0;">Live Job Log: <span id="mon-log-title" style="color:var(--cyan);">-</span></h3>
              <div class="row" style="gap:4px;">
                <button class="btn btn-sm btn-flt active" id="mflt-all" onclick="setMonLogFilter('all', this)">All</button>
                <button class="btn btn-sm btn-flt" id="mflt-mon" onclick="setMonLogFilter('mon', this)">Monitor</button>
                <button class="btn btn-sm btn-flt" id="mflt-err" onclick="setMonLogFilter('err', this)">Errors</button>
              </div>
            </div>
            <input type="text" id="mon-log-search" placeholder="Search selected job log..." oninput="renderSelectedMonJobLogs()">
            <div id="mon-log-box" class="log-box mt-8" style="height:440px;min-height:240px;">Klik tombol "Log" pada salah satu kartu job di sebelah kiri untuk memantau aktivitas real-time...</div>
          </div>
        </div>
      </div>

      <!-- SUB-TAB 3B: EXECUTION HISTORY -->
      <div id="mon-sub-history" class="mon-subpane">
        <div class="card">
          <div class="row" style="justify-content:space-between;margin-bottom:8px;flex-wrap:wrap;">
            <div>
              <h3 style="margin:0;">Execution History</h3>
              <div class="hint">Riwayat eksekusi sebelumnya lengkap dengan akses cepat ke file Excel hasil dan Audit Pack (.zip).</div>
            </div>
            <div class="row">
              <button class="btn btn-sm" onclick="loadRunHistoryUI()">Refresh</button>
              <button class="btn btn-sm btn-amber" onclick="runCleanupOldFiles()">Cleanup &gt;30 Days</button>
            </div>
          </div>
          <div style="max-height:520px;overflow-y:auto;">
            <table style="width:100%;border-collapse:collapse;font-size:12px;">
              <thead>
                <tr>
                  <th style="text-align:left;padding:7px 8px;border-bottom:1px solid var(--border);color:var(--muted);">Time</th>
                  <th style="text-align:left;padding:7px 8px;border-bottom:1px solid var(--border);color:var(--muted);">Config</th>
                  <th style="text-align:left;padding:7px 8px;border-bottom:1px solid var(--border);color:var(--muted);">Session</th>
                  <th style="text-align:left;padding:7px 8px;border-bottom:1px solid var(--border);color:var(--muted);">Mode</th>
                  <th style="text-align:left;padding:7px 8px;border-bottom:1px solid var(--border);color:var(--muted);">OK / Fail / Skip</th>
                  <th style="text-align:left;padding:7px 8px;border-bottom:1px solid var(--border);color:var(--muted);">Duration</th>
                  <th style="text-align:left;padding:7px 8px;border-bottom:1px solid var(--border);color:var(--muted);">Actions</th>
                </tr>
              </thead>
              <tbody id="hist-tbody"></tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  </div>

  <!-- ================= TAB 4: ASSETS (CREDENTIALS | RULES FILES) ================= -->
  <div id="view-assets" class="view">
    <div class="tab-shell">
      <div class="tab-subbar">
        <div class="row" style="gap:6px;">
          <button id="asub-btn-credentials" class="subtab-btn active" onclick="switchAssetSubTab('credentials', this)">&#128272; Credentials</button>
          <button id="asub-btn-rules" class="subtab-btn" onclick="switchAssetSubTab('rules', this)">&#128196; Rules Files</button>
          <button id="asub-btn-email" class="subtab-btn" onclick="switchAssetSubTab('email', this)">&#9993; Email Profiles (OWA)</button>
        </div>
        <span class="hint" style="margin:0;">Aset pendukung bersama lintas config (<code>auth.enc</code>, folder <code>rules\</code>, &amp; profil <b>Outlook Web</b>).</span>
      </div>

      <!-- SUB-TAB 4A: CREDENTIALS (WRITE-ONLY DPAPI VAULT) -->
      <div id="asset-sub-credentials" class="asset-subpane active">
        <div style="width:100%;max-width:1040px;margin:0 auto;display:flex;flex-direction:column;gap:12px;">
          <div class="card">
            <div class="row" style="justify-content:space-between;margin-bottom:8px;">
              <h3 style="margin:0;">Credentials Vault (<code>auth.enc</code>)</h3>
              <span id="auth-enc-badge" class="badge">Encryption: -</span>
            </div>
            <div class="row">
              <input type="text" id="auth-file-path" value="spv\auth.enc" placeholder="Contoh: spv\auth.enc">
              <button class="btn btn-sm" onclick="browseAuthFile()">Browse</button>
              <button class="btn btn-sm btn-blue" onclick="loadAuthVault()">Load Vault</button>
            </div>
            <div class="hint mt-6">Mode keamanan <b>Write-Only &amp; Blind Verification</b>: password tidak pernah dikirim ke browser. Gunakan <b>Verify</b> untuk cek kecocokan, atau <b>Change</b> untuk mengganti password.</div>
          </div>
          <div class="card">
            <div class="row" style="justify-content:space-between;margin-bottom:8px;">
              <h3 style="margin:0;">User &amp; Supervisor Profiles</h3>
              <div class="row">
                <button class="btn btn-sm btn-blue" onclick="openAddProfileModal()">+ Add Profile</button>
                <button id="btn-auth-save" class="btn btn-sm btn-primary" onclick="saveAuthMeta()" disabled>Save &amp; Encrypt</button>
              </div>
            </div>
            <table style="width:100%;border-collapse:collapse;font-size:12px;">
              <thead>
                <tr>
                  <th style="text-align:left;padding:7px 8px;border-bottom:1px solid var(--border);color:var(--muted);">Profile Alias</th>
                  <th style="text-align:left;padding:7px 8px;border-bottom:1px solid var(--border);color:var(--muted);">AS/400 User ID</th>
                  <th style="text-align:left;padding:7px 8px;border-bottom:1px solid var(--border);color:var(--muted);width:190px;">Password Status</th>
                  <th style="text-align:left;padding:7px 8px;border-bottom:1px solid var(--border);color:var(--muted);width:205px;">Actions</th>
                </tr>
              </thead>
              <tbody id="auth-tbody"></tbody>
            </table>
          </div>
        </div>
      </div>

      <!-- SUB-TAB 4B: RULES FILES EDITOR -->
      <div id="asset-sub-rules" class="asset-subpane">
        <div style="width:100%;max-width:1040px;margin:0 auto;display:flex;flex-direction:column;gap:12px;">
          <div class="card">
            <div class="row" style="justify-content:space-between;margin-bottom:8px;flex-wrap:wrap;">
              <div>
                <h3 style="margin:0;">Rules &amp; Reference Files (<code>rules\</code>)</h3>
                <div class="hint">Edit file tabel referensi teks atau CSV yang dipakai oleh blok <code>[TABLE]</code> dan <code>lookup:</code>.</div>
              </div>
              <div class="row">
                <select id="rules-select" style="width:240px;" onchange="loadRuleFile()"></select>
                <button class="btn btn-sm" onclick="newRuleFile()">+ New File</button>
                <button id="btn-rules-save" class="btn btn-sm btn-primary" onclick="saveRuleFile()" title="Save (Ctrl+S)" disabled>Save File</button>
              </div>
            </div>
            <textarea id="rules-editor" style="height:440px;font-family:Consolas,monospace;font-size:12px;" placeholder="Pilih file di folder rules\ atau klik + New File..."></textarea>
          </div>
        </div>
      </div>

      <!-- SUB-TAB 4C: OUTLOOK WEB (OWA) MULTI-EMAIL PROFILES -->
      <div id="asset-sub-email" class="asset-subpane">
        <div style="width:100%;max-width:1080px;margin:0 auto;display:flex;flex-direction:column;gap:12px;">
          <div class="card">
            <div class="row" style="justify-content:space-between;flex-wrap:wrap;gap:8px;margin-bottom:8px;">
              <div>
                <h3 style="margin:0;">Outlook Web (OWA) Sender Profiles — Multi-Account</h3>
                <div class="hint">Setiap profil menyimpan sesi login &amp; MFA terpisah di <code>data\mail_profiles\edge_&lt;ALIAS&gt;</code>. Mendukung <b>Microsoft 365</b> maupun <b>Exchange On-Premise OWA</b>.</div>
              </div>
              <div class="row" style="gap:6px;">
                <span id="mail-edge-badge" class="badge">Edge: -</span>
                <button class="btn btn-sm" onclick="loadMailProfilesUI()">Refresh</button>
                <button class="btn btn-sm btn-primary" onclick="openMailProfileModal(null)">+ Add Email Profile</button>
              </div>
            </div>
            <div class="pill-box" style="font-size:11.5px;color:#cbd5e1;margin-bottom:10px;">
              <b>Alur Cepat Setup 1 Kali:</b> (1) Klik <b>+ Add Email Profile</b> &rarr; isi alias (misal <code>MAIL_OPS</code>) &amp; URL OWA kantor &rarr; (2) Klik <b>Login OWA</b> dan selesaikan login + MFA (jendela email boleh dibiarkan terbuka maupun ditutup) &rarr; (3) Klik <b>Check</b> atau <b>Test</b> — pengiriman berjalan <b>100% di background tanpa membuka jendela baru yang terlihat</b>.
            </div>
            <div style="overflow-x:auto;">
              <table style="width:100%;border-collapse:collapse;font-size:12px;">
                <thead>
                  <tr>
                    <th style="text-align:left;padding:7px 8px;border-bottom:1px solid var(--border);color:var(--muted);width:140px;">Profile Alias</th>
                    <th style="text-align:left;padding:7px 8px;border-bottom:1px solid var(--border);color:var(--muted);">Outlook Web URL &amp; Defaults</th>
                    <th style="text-align:left;padding:7px 8px;border-bottom:1px solid var(--border);color:var(--muted);width:140px;">Session</th>
                    <th style="text-align:left;padding:7px 8px;border-bottom:1px solid var(--border);color:var(--muted);width:295px;">Actions</th>
                  </tr>
                </thead>
                <tbody id="mail-prof-tbody"></tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
    </div>
    <footer class="app-footer">
      <span>RPA AS/400 Studio &middot; Auto-Detect PCOMM &amp; IBM i ACS</span>
      <span><b>Copyright &copy; Hendrawan CBS 2026.</b> All Rights Reserved.</span>
    </footer>
  </div>
</div>

<div id="trace-viewer-modal" style="position:fixed;inset:0;background:rgba(0,0,0,.72);backdrop-filter:blur(2px);display:none;align-items:center;justify-content:center;z-index:105;" onclick="if(event.target===this) closeModal('trace-viewer-modal')">
  <div class="trace-modal-box">
    <div class="row" style="justify-content:space-between;flex-wrap:wrap;gap:8px;margin-bottom:8px;">
      <div class="row" style="gap:8px;flex-wrap:wrap;">
        <b style="font-size:14px;">Screen Activity Trace Viewer (24&times;80)</b>
        <span class="badge cyan" id="trace-count-badge">0 frames</span>
      </div>
      <div class="row" style="gap:6px;flex-wrap:wrap;">
        <select id="trace-file-select" style="width:280px;" onchange="loadScreenTracePath(this.value)" title="Pilih file rekaman Screen Activity Trace"></select>
        <button class="btn btn-sm" onclick="refreshTraceFileList()" title="Muat ulang daftar file trace">Refresh</button>
        <button class="btn btn-sm" id="btn-trace-open-txt" onclick="openCurrentTraceTxt()" title="Buka file .txt mentah di Windows Notepad" disabled>Open .txt</button>
        <button class="btn btn-sm" onclick="closeModal('trace-viewer-modal')">Close</button>
      </div>
    </div>
    <div class="trace-toolbar">
      <div class="row" style="gap:5px;flex-wrap:wrap;">
        <button class="btn btn-sm" id="btn-tr-first" onclick="stepTraceFrame('first')" title="Frame Pertama">&#9198; First</button>
        <button class="btn btn-sm" id="btn-tr-prev" onclick="stepTraceFrame('prev')" title="Frame Sebelumnya (Panah Kiri)">&#9664; Prev</button>
        <button class="btn btn-sm" id="btn-tr-next" onclick="stepTraceFrame('next')" title="Frame Berikutnya (Panah Kanan)">Next &#9654;</button>
        <button class="btn btn-sm" id="btn-tr-last" onclick="stepTraceFrame('last')" title="Frame Terakhir">Last &#9197;</button>
        <span id="trace-pos-lbl" style="font-size:11.5px;color:var(--muted);margin-left:4px;">0 / 0</span>
      </div>
      <div class="row" style="gap:8px;flex-wrap:wrap;">
        <label class="chk" style="font-size:11.5px;"><input type="checkbox" id="trace-hl-diff" checked onchange="renderActiveTraceFrame()"> Highlight Diff</label>
        <label class="chk" style="font-size:11.5px;"><input type="checkbox" id="trace-only-err" onchange="renderTraceFrameList()"> Errors / Fails Only</label>
        <input type="search" id="trace-search-input" autocomplete="off" spellcheck="false" style="width:210px;" placeholder="Cari aksi / teks di layar..." oninput="renderTraceFrameList()">
      </div>
    </div>
    <div class="trace-body-grid">
      <div class="trace-list-pane" id="trace-frame-list"></div>
      <div class="trace-screen-pane">
        <div id="trace-frame-meta" class="trace-meta-bar"></div>
        <div id="trace-screen-box" class="trace-5250-screen">Belum ada data Screen Activity Trace.</div>
      </div>
    </div>
  </div>
</div>

<div id="palette-modal" style="position:fixed;inset:0;background:rgba(0,0,0,.68);backdrop-filter:blur(2px);display:none;align-items:center;justify-content:center;z-index:99;" onclick="if(event.target===this) closeModal('palette-modal')">
  <div class="pal-modal-box">
    <div class="row" style="justify-content:space-between;">
      <div class="row" style="gap:8px;flex-wrap:wrap;">
        <b style="font-size:14px;">Add RPA Step</b>
        <span class="badge" id="palette-count-badge">19 core actions</span>
        <span style="font-size:11px;color:var(--muted);">&#8593;&#8595;&#8592;&#8594; Navigate &middot; Enter Select &middot; Esc Close</span>
      </div>
      <button class="btn btn-sm" onclick="closeModal('palette-modal')">Close</button>
    </div>
    <div class="mt-8">
      <input type="search" id="palette-search" autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false" aria-autocomplete="none" data-lpignore="true" data-1p-ignore="true" placeholder="Search 19 core actions or modes (input, subfile, cursor, read, wait, capture, email, dialog, stop)..." title="Ketik nama aksi atau sub-mode (mis. subfile, disappear, clean, email, stop); gunakan panah lalu Enter" oninput="renderPaletteItems(true)" onkeydown="onPaletteSearchKey(event)">
    </div>
    <div class="pal-pills" id="palette-cat-pills">
      <button class="pal-pill active" data-cat="all" onclick="setPaletteCat('all')" title="Tampilkan semua 19 aksi inti RPA">All</button>
      <button class="pal-pill" data-cat="input" onclick="setPaletteCat('input')" title="Input teks, kursor, dan tombol 5250">Input &amp; 5250</button>
      <button class="pal-pill" data-cat="read" onclick="setPaletteCat('read')" title="Baca layar, tunggu teks/OIA, dan dump">Read &amp; Wait</button>
      <button class="pal-pill" data-cat="out" onclick="setPaletteCat('out')" title="Mark, capture, simpan Excel, variabel, lookup, email/ZIP, dan log">Evidence &amp; Data</button>
      <button class="pal-pill" data-cat="flow" onclick="setPaletteCat('flow')" title="If/Else, loop/monitor, subflow, flow control, dialog operator, dan auth">Logic &amp; Flow</button>
    </div>
    <div id="palette-grid" class="pal-grid"></div>
  </div>
</div>

<div id="ruler-modal" style="position:fixed;inset:0;background:rgba(0,0,0,.7);display:none;align-items:center;justify-content:center;z-index:100;" onclick="if(event.target===this) closeModal('ruler-modal')">
  <div style="background:var(--panel);border:1px solid var(--border);border-radius:10px;padding:16px;width:820px;max-width:95vw;max-height:88vh;overflow-y:auto;">
    <div class="row" style="justify-content:space-between;">
      <b>Table Column Ruler (1-Based Start &amp; Length)</b>
      <button class="btn btn-sm" onclick="closeModal('ruler-modal')">Close</button>
    </div>
    <div class="hint mt-6">Drag (seret) di atas teks baris untuk membaca <b>Posisi Awal</b> dan <b>Panjang</b> secara otomatis, lalu klik <b>+ Tambah Kolom Ini</b>.</div>
    <div id="ruler-grid" class="mt-8" style="background:#060c16;border:1px solid var(--border);border-radius:6px;padding:8px;font-family:Consolas,monospace;font-size:11px;line-height:1.35;color:#7dd3fc;overflow-x:auto;user-select:none;"></div>
    <div class="card mt-8" style="padding:10px;">
      <div class="row" style="justify-content:space-between;flex-wrap:wrap;gap:8px;">
        <div>
          <span style="font-size:11.5px;">Hasil Blok: <b id="ruler-pick-info" style="color:var(--accent)">Belum ada blok</b></span>
          <div style="font-size:11.5px;margin-top:2px;">Cuplikan: <b id="ruler-pick-sample" style="color:#fff">-</b></div>
        </div>
        <div class="row">
          <input type="text" id="ruler-col-name" style="width:140px;" placeholder="Column Name (e.g. CODE)">
          <select id="ruler-col-type" style="width:88px;" title="Tipe data kolom: Text (str), Int (bilangan bulat), atau Float (desimal)"><option value="str">Text</option><option value="int">Int</option><option value="float">Float</option></select>
          <button class="btn btn-sm btn-primary" onclick="applyRulerSelectionToTable()">+ Add Column</button>
        </div>
      </div>
    </div>
  </div>
</div>

<div id="dbg-vars-modal" style="position:fixed;inset:0;background:rgba(0,0,0,.68);display:none;align-items:center;justify-content:center;z-index:100;" onclick="if(event.target===this) closeModal('dbg-vars-modal')">
  <div style="background:var(--panel);border:1px solid var(--border);border-radius:10px;padding:16px;width:620px;max-width:94vw;max-height:85vh;overflow-y:auto;">
    <div class="row" style="justify-content:space-between;">
      <b>Debug Variable Inspector</b>
      <div class="row">
        <button class="btn btn-sm" onclick="refreshDebugVarsModal()">Refresh</button>
        <button class="btn btn-sm" onclick="closeModal('dbg-vars-modal')">Close</button>
      </div>
    </div>
    <div id="dbg-vars-body" class="mt-8" style="font-family:Consolas,monospace;font-size:12px;"></div>
  </div>
</div>

<div id="snippet-modal" style="position:fixed;inset:0;background:rgba(0,0,0,.68);display:none;align-items:center;justify-content:center;z-index:99;" onclick="if(event.target===this) closeModal('snippet-modal')">
  <div style="background:var(--panel);border:1px solid var(--border);border-radius:10px;padding:16px;width:780px;max-width:94vw;max-height:86vh;overflow-y:auto;">
    <div class="row" style="justify-content:space-between;flex-wrap:wrap;">
      <b>Custom Snippet Manager (<code>snippets\*.txt</code>)</b>
      <div class="row">
        <button class="btn btn-sm btn-primary" onclick="openSnippetEditorModal(null)">+ New Snippet</button>
        <button class="btn btn-sm" onclick="closeModal('snippet-modal')">Close</button>
      </div>
    </div>
    <div class="row mt-8">
      <input type="text" id="snippet-search" placeholder="Search snippets..." oninput="renderSnippetList()">
      <button class="btn btn-sm" onclick="loadSnippetsFromDisk()">Refresh</button>
    </div>
    <div id="snippet-list-wrap" class="mt-8" style="max-height:58vh;overflow-y:auto;"></div>
  </div>
</div>

<div id="snippet-edit-modal" style="position:fixed;inset:0;background:rgba(0,0,0,.72);display:none;align-items:center;justify-content:center;z-index:105;" onclick="if(event.target===this) closeModal('snippet-edit-modal')">
  <div style="background:var(--panel);border:1px solid var(--border);border-radius:10px;padding:16px;width:580px;max-width:94vw;max-height:86vh;overflow-y:auto;">
    <div class="row" style="justify-content:space-between;margin-bottom:8px;">
      <b id="se-title">New Snippet</b>
      <button class="btn btn-sm" onclick="closeModal('snippet-edit-modal')">Close</button>
    </div>
    <input type="hidden" id="se-old-path">
    <label title="Nama snippet akan dijadikan nama file di folder snippets\">Snippet Name (saved in <code>snippets\</code>)</label>
    <input type="text" id="se-name" placeholder="e.g. Login_Main_Menu">
    <label class="mt-8" title="Penjelasan singkat kegunaan snippet ini">Short Description</label>
    <input type="text" id="se-desc" placeholder="Brief description of this snippet">
    <label class="mt-8" title="Kode DSL standar yang akan disisipkan ke Designer">Standard DSL Code</label>
    <textarea id="se-code" style="height:220px;font-family:Consolas,monospace;font-size:12px;white-space:pre;" spellcheck="false"></textarea>
    <div class="row mt-10" style="justify-content:flex-end;">
      <button class="btn btn-sm" onclick="closeModal('snippet-edit-modal')">Cancel</button>
      <button class="btn btn-sm btn-primary" onclick="submitSaveSnippet()">Save Snippet</button>
    </div>
  </div>
</div>

<div id="validate-modal" style="position:fixed;inset:0;background:rgba(0,0,0,.72);display:none;align-items:center;justify-content:center;z-index:110;" onclick="if(event.target===this) closeModal('validate-modal')">
  <div style="background:var(--panel);border:1px solid var(--border);border-radius:10px;padding:16px;width:620px;max-width:94vw;max-height:86vh;overflow-y:auto;">
    <div class="row" style="justify-content:space-between;">
      <b id="validate-modal-title">Validation Results</b>
      <button class="btn btn-sm" onclick="closeModal('validate-modal')">Close</button>
    </div>
    <div id="validate-body" class="mt-8"></div>
  </div>
</div>

<div id="preview-modal" style="position:fixed;inset:0;background:rgba(0,0,0,.68);display:none;align-items:center;justify-content:center;z-index:99;" onclick="if(event.target===this) closeModal('preview-modal')">
  <div style="background:var(--panel);border:1px solid var(--border);border-radius:10px;padding:16px;width:780px;max-width:94vw;max-height:86vh;overflow-y:auto;">
    <div class="row" style="justify-content:space-between;"><b>Excel Preview (First 5 Rows)</b><button class="btn btn-sm" onclick="closeModal('preview-modal')">Close</button></div>
    <div id="preview-hints" class="mt-8"></div>
    <div id="preview-table-wrap" class="mt-8" style="overflow-x:auto;"></div>
  </div>
</div>

<div id="verify-modal" style="position:fixed;inset:0;background:rgba(0,0,0,.68);display:none;align-items:center;justify-content:center;z-index:99;" onclick="if(event.target===this) closeVerifyModal()">
  <div style="background:var(--panel);border:1px solid var(--border);border-radius:10px;padding:16px;width:430px;max-width:94vw;">
    <div class="row" style="justify-content:space-between;margin-bottom:8px;"><b>Verify Password</b><button class="btn btn-sm" onclick="closeVerifyModal()">Close</button></div>
    <div id="verify-info" class="hint" style="margin-bottom:8px;"></div>
    <label title="Ketik password untuk mencocokkan dengan brankas terenkripsi">Enter Password to Verify</label>
    <input type="password" id="verify-pwd-input" autocomplete="off" onkeydown="if(event.key==='Enter') submitVerifyPassword()">
    <div id="verify-result" style="margin-top:9px;padding:9px 11px;border-radius:7px;font-weight:600;font-size:12px;display:none;"></div>
    <div class="row mt-10" style="justify-content:flex-end;"><button class="btn btn-sm" onclick="closeVerifyModal()">Close</button><button class="btn btn-sm btn-primary" onclick="submitVerifyPassword()">Verify</button></div>
  </div>
</div>

<div id="changepwd-modal" style="position:fixed;inset:0;background:rgba(0,0,0,.68);display:none;align-items:center;justify-content:center;z-index:99;" onclick="if(event.target===this) closeChangePwdModal()">
  <div style="background:var(--panel);border:1px solid var(--border);border-radius:10px;padding:16px;width:430px;max-width:94vw;">
    <div class="row" style="justify-content:space-between;margin-bottom:8px;"><b>Change Profile Password</b><button class="btn btn-sm" onclick="closeChangePwdModal()">Close</button></div>
    <div id="changepwd-info" class="hint" style="margin-bottom:8px;"></div>
    <label title="Masukkan password baru untuk profil ini">New Password</label><input type="password" id="cp-new-1" autocomplete="off">
    <label class="mt-8" title="Ulangi password baru untuk konfirmasi">Confirm New Password</label><input type="password" id="cp-new-2" autocomplete="off" onkeydown="if(event.key==='Enter') submitChangePassword()">
    <div class="row mt-10" style="justify-content:flex-end;"><button class="btn btn-sm" onclick="closeChangePwdModal()">Cancel</button><button class="btn btn-sm btn-primary" onclick="submitChangePassword()">Save</button></div>
  </div>
</div>

<div id="addprof-modal" style="position:fixed;inset:0;background:rgba(0,0,0,.68);display:none;align-items:center;justify-content:center;z-index:99;" onclick="if(event.target===this) closeAddProfileModal()">
  <div style="background:var(--panel);border:1px solid var(--border);border-radius:10px;padding:16px;width:430px;max-width:94vw;">
    <div class="row" style="justify-content:space-between;margin-bottom:8px;"><b>Add New Profile</b><button class="btn btn-sm" onclick="closeAddProfileModal()">Close</button></div>
    <label title="Nama singkat profil (tanpa spasi), misal OPERATOR atau SPV">Profile Alias</label><input type="text" id="ap-alias" placeholder="e.g. OPERATOR">
    <label class="mt-8" title="User ID login AS/400">AS/400 User ID</label><input type="text" id="ap-user" placeholder="e.g. USR01">
    <label class="mt-8" title="Password akun AS/400 (akan dienkripsi DPAPI Windows)">Password</label><input type="password" id="ap-pass-1" autocomplete="off">
    <label class="mt-8" title="Ketik ulang password yang sama">Confirm Password</label><input type="password" id="ap-pass-2" autocomplete="off" onkeydown="if(event.key==='Enter') submitAddProfile()">
    <div class="row mt-10" style="justify-content:flex-end;"><button class="btn btn-sm" onclick="closeAddProfileModal()">Cancel</button><button class="btn btn-sm btn-primary" onclick="submitAddProfile()">Save &amp; Encrypt</button></div>
  </div>
</div>


<div id="schedule-modal" style="position:fixed;inset:0;background:rgba(0,0,0,.72);display:none;align-items:center;justify-content:center;z-index:112;" onclick="if(event.target===this) closeModal('schedule-modal')">
  <div style="background:var(--panel);border:1px solid var(--border);border-radius:10px;padding:16px;width:650px;max-width:95vw;max-height:88vh;overflow-y:auto;">
    <div class="row" style="justify-content:space-between;margin-bottom:10px;">
      <b id="sch-modal-title">New Schedule</b>
      <button class="btn btn-sm" onclick="closeModal('schedule-modal')">Close</button>
    </div>
    <input type="hidden" id="sch-edit-id">
    <div class="grid-2">
      <div><label>Schedule Name</label><input type="text" id="sch-name" placeholder="e.g. Morning_EOD_Monitor"></div>
      <div><label title="Sequential = jalankan antrean 1 per 1 berurutan | Parallel = jalankan bersamaan di banyak sesi PC5250">Execution Mode</label>
        <select id="sch-exec-mode" title="Sequential = 1 per 1 | Parallel = bersamaan lintas sesi">
          <option value="sequential">Sequential</option>
          <option value="parallel">Parallel</option>
        </select>
      </div>
    </div>

    <div class="grid-2 mt-8">
      <div><label title="Tipe jadwal: Daily = tiap hari, Mon-Fri = hari kerja, Interval = berulang tiap N menit, Once = sekali di tanggal & jam tertentu">Schedule Type</label>
        <select id="sch-type" onchange="toggleSchTypeInputs()" title="Daily = harian | Mon-Fri = Senin-Jumat | Interval = ulang tiap N menit | Once = sekali jalan">
          <option value="daily">Daily</option>
          <option value="weekdays">Mon–Fri</option>
          <option value="interval">Interval</option>
          <option value="once">Once</option>
        </select>
      </div>
      <div style="display:flex;align-items:flex-end;padding-bottom:6px;">
        <label class="chk"><input type="checkbox" id="sch-enabled" checked> Enable Schedule</label>
      </div>
    </div>

    <!-- PICKER HARIAN / HARI KERJA (100% KLIK) -->
    <div id="sch-time-wrap" class="pill-box mt-8">
      <label>Start Time (24-Hour Format)</label>
      <div class="row" style="gap:6px;">
        <select id="sch-hour" style="width:95px;"></select>
        <b>:</b>
        <select id="sch-min" style="width:95px;"></select>
        <span style="font-size:11px;color:var(--muted);">24-Hour Local Time</span>
      </div>
      <div class="preset-chips">
        <button type="button" class="preset-chip" onclick="setSchHM('07','00')">07:00</button>
        <button type="button" class="preset-chip" onclick="setSchHM('08','00')">08:00</button>
        <button type="button" class="preset-chip" onclick="setSchHM('09','00')">09:00</button>
        <button type="button" class="preset-chip" onclick="setSchHM('12','00')">12:00</button>
        <button type="button" class="preset-chip" onclick="setSchHM('15','00')">15:00</button>
        <button type="button" class="preset-chip" onclick="setSchHM('17','00')">17:00</button>
        <button type="button" class="preset-chip" onclick="setSchHM('22','00')">22:00</button>
      </div>
    </div>

    <!-- INTERVAL PICKER -->
    <div id="sch-int-wrap" class="pill-box mt-8" style="display:none;">
      <label>Repeat Every (Minutes)</label>
      <div class="row" style="gap:8px;">
        <input type="number" id="sch-int-min" min="1" value="30" style="width:110px;">
        <span style="font-size:11.5px;color:var(--muted);">minutes</span>
      </div>
      <div class="preset-chips">
        <button type="button" class="preset-chip" onclick="document.getElementById('sch-int-min').value='5'">Every 5m</button>
        <button type="button" class="preset-chip" onclick="document.getElementById('sch-int-min').value='10'">Every 10m</button>
        <button type="button" class="preset-chip" onclick="document.getElementById('sch-int-min').value='15'">Every 15m</button>
        <button type="button" class="preset-chip" onclick="document.getElementById('sch-int-min').value='30'">Every 30m</button>
        <button type="button" class="preset-chip" onclick="document.getElementById('sch-int-min').value='60'">Every 1h</button>
        <button type="button" class="preset-chip" onclick="document.getElementById('sch-int-min').value='120'">Every 2h</button>
      </div>
    </div>

    <!-- RUN ONCE PICKER -->
    <div id="sch-once-wrap" class="pill-box mt-8" style="display:none;">
      <label>Start Date &amp; Time</label>
      <div class="row" style="gap:8px;flex-wrap:wrap;">
        <input type="date" id="sch-once-date" style="width:170px;" onclick="this.showPicker && this.showPicker()">
        <select id="sch-once-hour" style="width:92px;"></select>
        <b>:</b>
        <select id="sch-once-min" style="width:92px;"></select>
      </div>
      <div class="preset-chips">
        <button type="button" class="preset-chip" onclick="setSchOnceOffsetMin(5)">+5 min</button>
        <button type="button" class="preset-chip" onclick="setSchOnceOffsetMin(15)">+15 min</button>
        <button type="button" class="preset-chip" onclick="setSchOnceOffsetMin(30)">+30 min</button>
        <button type="button" class="preset-chip" onclick="setSchOnceOffsetMin(60)">+1 hr</button>
        <button type="button" class="preset-chip" onclick="setSchOnceTomorrow('08','00')">Tomorrow 08:00</button>
      </div>
    </div>

    <div class="sub-builder-box mt-10">
      <div class="sub-builder-head">
        <span class="sub-builder-title">WORKFLOWS IN THIS SCHEDULE</span>
        <button class="btn btn-sm" onclick="addScheduleEntryRow()">+ Add Workflow</button>
      </div>
      <div id="sch-entries-wrap"></div>
    </div>
    <div class="row mt-10" style="justify-content:flex-end;">
      <button class="btn btn-sm" onclick="closeModal('schedule-modal')">Cancel</button>
      <button class="btn btn-sm btn-primary" onclick="submitSaveSchedule()">Save Schedule</button>
    </div>
  </div>
</div>

<div id="mail-prof-modal" style="position:fixed;inset:0;background:rgba(0,0,0,.72);display:none;align-items:center;justify-content:center;z-index:112;" onclick="if(event.target===this) closeModal('mail-prof-modal')">
  <div style="background:var(--panel);border:1px solid var(--border);border-radius:10px;padding:16px;width:560px;max-width:95vw;max-height:88vh;overflow-y:auto;">
    <div class="row" style="justify-content:space-between;margin-bottom:10px;">
      <b id="mp-modal-title">Add Outlook Web (OWA) Profile</b>
      <button class="btn btn-sm" onclick="closeModal('mail-prof-modal')">Close</button>
    </div>
    <input type="hidden" id="mp-orig-alias">
    <div class="grid-2">
      <div><label title="Nama profil email tanpa spasi, contoh: MAIL_OPS">Profile Alias</label><input type="text" id="mp-alias" placeholder="e.g. MAIL_OPS"></div>
      <div><label title="Batas maksimal ukuran total lampiran (MB) saat Auto-ZIP">Max Attachment Size (MB)</label><input type="number" id="mp-max-mb" min="1" value="10"></div>
    </div>
    <div class="mt-8">
      <label title="Alamat URL Outlook Web (Microsoft 365 atau Exchange On-Premise kantor)">Outlook Web (OWA) URL</label>
      <input type="text" id="mp-url" value="https://outlook.cloud.microsoft/mail/" placeholder="https://outlook.cloud.microsoft/mail/">
      <div class="preset-chips">
        <button type="button" class="preset-chip" onclick="document.getElementById('mp-url').value='https://outlook.cloud.microsoft/mail/'">Microsoft 365 (outlook.cloud.microsoft)</button>
        <button type="button" class="preset-chip" onclick="document.getElementById('mp-url').value='https://outlook.office.com/mail/'">Microsoft 365 (outlook.office.com)</button>
        <button type="button" class="preset-chip" onclick="document.getElementById('mp-url').value='https://outlook.office365.com/mail/'">Office 365 (outlook.office365.com)</button>
      </div>
    </div>
    <div class="grid-2 mt-8">
      <div><label title="Daftar penerima CC otomatis (opsional, pisahkan dengan tanda ;)">Default CC (optional)</label><input type="text" id="mp-cc" placeholder="e.g. spv@bank.co.id"></div>
      <div><label title="Daftar penerima BCC otomatis (opsional, pisahkan dengan tanda ;)">Default BCC (optional)</label><input type="text" id="mp-bcc" placeholder=""></div>
    </div>
    <div class="grid-2 mt-8">
      <div><label title="Batas waktu tunggu halaman OWA siap (dalam detik)">OWA Timeout (sec)</label><input type="number" id="mp-timeout" min="15" value="45"></div>
      <div><label title="Folder sesi browser Edge terisolasi untuk menyimpan login OWA">Edge Session Folder</label><input type="text" disabled value="Auto: data\mail_profiles\edge_<ALIAS>"></div>
    </div>
    <div class="mt-8">
      <label title="Tanda tangan otomatis yang ditambahkan di bagian bawah isi email (opsional)">Auto Signature (optional)</label>
      <textarea id="mp-sig" style="height:68px;" placeholder="e.g. Best regards,&#10;AS/400 Operations Bot"></textarea>
    </div>
    <div class="row mt-10" style="justify-content:flex-end;">
      <button class="btn btn-sm" onclick="closeModal('mail-prof-modal')">Cancel</button>
      <button class="btn btn-sm btn-primary" onclick="submitSaveMailProfile()">Save Profile</button>
    </div>
  </div>
</div>

<div id="mail-test-modal" style="position:fixed;inset:0;background:rgba(0,0,0,.72);display:none;align-items:center;justify-content:center;z-index:113;" onclick="if(event.target===this) closeModal('mail-test-modal')">
  <div style="background:var(--panel);border:1px solid var(--border);border-radius:10px;padding:16px;width:520px;max-width:95vw;">
    <div class="row" style="justify-content:space-between;margin-bottom:8px;">
      <b>Test Outlook Web (OWA): <span id="mt-alias-lbl" style="color:var(--accent);">-</span></b>
      <button class="btn btn-sm" onclick="closeModal('mail-test-modal')">Close</button>
    </div>
    <input type="hidden" id="mt-alias">
    <div class="hint" style="margin-bottom:8px;">Berjalan <b>diam-diam di background (headless / background tab)</b> tanpa membuka jendela baru dan tetap aman walau jendela Outlook Web lain sedang terbuka.</div>
    <label title="Alamat email tujuan uji coba">Recipient (To)</label>
    <input type="text" id="mt-to" placeholder="e.g. user@bank.co.id">
    <label class="mt-8" title="Judul email uji coba">Subject</label>
    <input type="text" id="mt-subject" value="Test RPA AS/400 Studio — Outlook Web">
    <label class="mt-8" title="Isi pesan email uji coba">Message Body</label>
    <textarea id="mt-body" style="height:82px;">Halo,

Ini adalah pesan uji coba otomatis dari RPA AS/400 Studio via Outlook Web (OWA).</textarea>
    <label class="mt-8" title="Pilih simpan ke Draft dulu atau langsung kirim email uji coba">Test Execution Mode</label>
    <select id="mt-action" title="Draft = simpan ke folder Draft Outlook dulu | Send Now = langsung kirim email sekarang">
      <option value="draft">Draft</option>
      <option value="send">Send Now</option>
    </select>
    <div id="mt-result" class="mt-8" style="display:none;padding:8px 10px;border-radius:6px;font-size:12px;font-weight:600;"></div>
    <div class="row mt-10" style="justify-content:flex-end;">
      <button class="btn btn-sm" onclick="closeModal('mail-test-modal')">Close</button>
      <button class="btn btn-sm btn-primary" id="btn-mt-run" onclick="submitMailTestSend()">Run Test</button>
    </div>
  </div>
</div>
<div id="subfile-modal" style="position:fixed;inset:0;background:rgba(0,0,0,.74);display:none;align-items:center;justify-content:center;z-index:115;" onclick="if(event.target===this) closeModal('subfile-modal')">
  <div style="background:var(--panel);border:1px solid var(--border);border-radius:10px;padding:16px;width:880px;max-width:96vw;max-height:90vh;overflow-y:auto;">
    <div class="row" style="justify-content:space-between;margin-bottom:8px;">
      <b>Visual Subfile Mapper (<code>read_subfile:</code>)</b>
      <button class="btn btn-sm" onclick="closeModal('subfile-modal')">Close</button>
    </div>
    <div class="hint" style="margin-bottom:8px;">1) Klik nomor baris atau atur <b>Start/End Row</b> tabel subfile &nbsp;&middot;&nbsp; 2) Drag-select di atas layar untuk menandai setiap kolom lalu klik <b>+ Add Column</b> &nbsp;&middot;&nbsp; 3) Cek hasil ekstraksi di tabel pratinjau bawah lalu klik <b>Insert Step</b>.</div>
    <div class="grid-4">
      <div><label>Start Row</label><input type="number" id="sf-row-start" min="1" max="27" value="8" oninput="renderSubfileMapperScreen();renderSubfilePreviewTable()"></div>
      <div><label>End Row</label><input type="number" id="sf-row-end" min="1" max="27" value="18" oninput="renderSubfileMapperScreen();renderSubfilePreviewTable()"></div>
      <div><label>End Marker Text</label><input type="text" id="sf-end-text" value="Bottom" placeholder="e.g. Bottom"></div>
      <div><label>Output Sheet</label><input type="text" id="sf-out-sheet" value="Subfile_Data" placeholder="Subfile_Data"></div>
    </div>
    <div id="sf-screen-grid" class="mt-8" style="background:#050a05;border:1px solid #14532d;border-radius:6px;padding:7px;font-family:Consolas,monospace;font-size:11px;line-height:1.3;color:#33ff66;overflow-x:auto;max-height:270px;overflow-y:auto;user-select:none;"></div>
    <div class="card mt-8" style="padding:10px;">
      <div class="row" style="justify-content:space-between;flex-wrap:wrap;gap:8px;">
        <div style="font-size:11.5px;">Selection: <b id="sf-sel-info" style="color:var(--accent)">Drag on screen above</b> &nbsp;|&nbsp; Sample: <b id="sf-sel-sample" style="color:#fff">-</b></div>
        <div class="row" style="gap:6px;flex-wrap:wrap;">
          <input type="text" id="sf-col-name" style="width:130px;" placeholder="Column Name (e.g. ACC)">
          <button class="btn btn-sm btn-primary" onclick="addSubfileColumnFromSel()">+ Add Column</button>
          <button class="btn btn-sm" onclick="useSubfileSelAsEndMarker()">Set as End Marker</button>
        </div>
      </div>
      <div id="sf-cols-chips" class="preset-chips mt-8"></div>
    </div>
    <div class="grid-2 mt-8">
      <div><label>Max Pages</label><input type="number" id="sf-max-pages" min="1" value="50"></div>
      <div><label>Reference Tag (optional)</label><input type="text" id="sf-tag" placeholder="e.g. CIF=[CIF]"></div>
    </div>
    <div class="mt-8">
      <label>Live Extraction Preview (Current Screen)</label>
      <div id="sf-preview-wrap" style="max-height:150px;overflow:auto;background:#070b14;border:1px solid var(--border);border-radius:6px;padding:6px;font-size:11.5px;"></div>
    </div>
    <div class="row mt-10" style="justify-content:flex-end;">
      <button class="btn btn-sm" onclick="closeModal('subfile-modal')">Cancel</button>
      <button id="btn-sf-insert" class="btn btn-sm btn-primary" onclick="commitSubfileMapperStep()" disabled>Insert read_subfile:</button>
    </div>
  </div>
</div>

<div id="history-modal" style="position:fixed;inset:0;background:rgba(0,0,0,.72);display:none;align-items:center;justify-content:center;z-index:116;" onclick="if(event.target===this) closeModal('history-modal')">
  <div style="background:var(--panel);border:1px solid var(--border);border-radius:10px;padding:16px;width:660px;max-width:95vw;max-height:86vh;overflow-y:auto;">
    <div class="row" style="justify-content:space-between;margin-bottom:8px;">
      <b>Workflow Version History (<code>configs\.history\</code>)</b>
      <div class="row" style="gap:6px;">
        <button class="btn btn-sm" onclick="openConfigHistoryModal()" title="Muat ulang daftar riwayat versi">Refresh</button>
        <button class="btn btn-sm" onclick="closeModal('history-modal')">Close</button>
      </div>
    </div>
    <div class="hint" style="margin-bottom:8px;">Setiap kali Anda menekan <b>Save</b>, versi sebelumnya otomatis dicadangkan di sini (maks. 15 versi). Klik <b>Restore</b> untuk mengembalikan versi lama — versi aktif saat ini juga ikut dicadangkan sehingga aman.</div>
    <div id="history-list-wrap" class="mt-8" style="max-height:58vh;overflow-y:auto;"></div>
  </div>
</div>

<div id="cmdk-modal" onclick="if(event.target===this) closeCmdK()">
  <div class="cmdk-box">
    <div class="cmdk-head">
      <span style="color:var(--accent);font-weight:700;">&#8984;</span>
      <input type="search" id="cmdk-input" autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false" aria-autocomplete="none" data-lpignore="true" data-1p-ignore="true" placeholder="Search settings, actions, steps, modules, assets, trace... (? setting, @ module, # step)" oninput="renderCmdKList()" onkeydown="onCmdKKeyDown(event)">
      <span id="cmdk-count" class="cmdk-kbd">0</span>
      <span class="cmdk-kbd">ESC</span>
    </div>
    <div id="cmdk-cats" class="cmdk-cats"></div>
    <div id="cmdk-list" class="cmdk-list"></div>
    <div class="cmdk-foot">
      <span>&#8593;&#8595; Navigate &middot; Enter Open / Jump &middot; Tab Switch Category</span>
      <span>Prefixes: <code>?</code> Settings &middot; <code>@</code> Modules &middot; <code>#</code> Workflow Steps &middot; <code>+</code> Add Step</span>
    </div>
  </div>
</div>

<div id="var-ac-menu" class="var-ac-menu"></div>
<div id="toast" style="position:fixed;bottom:34px;right:16px;background:#064e3b;color:#ecfdf5;border:1px solid var(--accent);padding:9px 14px;border-radius:8px;font-weight:600;display:none;z-index:200;max-width:560px;"></div>
<script>
const BUILTIN_VARS = [
  "ROW_INDEX", "TIMESTAMP", "AUTH_PROFILE", "AUTH_USER", "AUTH_PASS",
  "FILL_OK", "FILL_REASON", "READ_OK", "READ_REASON",
  "WAIT_OK", "WAIT_MATCHED", "WAIT_REASON", "SCREEN_READY", "OIA_CODE", "OIA_STATUS",
  "LAST_LINE24", "LAST_SNAP_IMG", "LAST_ERR_IMG", "LAST_DUMP_FILE", "DUMP_PAGES", "DUMP_LINES", "DUMP_MATCH_COUNT", "LAST_ZIP_FILE", "LAST_MARK_COUNT",
  "LOG_FILE", "OUTPUT_FILE", "SUBFILE_COUNT",
  "LOOKUP_OK", "HAS_ERROR", "MONITOR_LOOP", "MONITOR_ELAPSED",
  "MAIL_OK", "MAIL_REASON", "MAIL_ATTACH_COUNT",
  "CURSOR_OK", "CURSOR_REASON", "CURSOR_ROW", "CURSOR_COL",
  "SUMMARY_TEXT", "SUMMARY_FILE",
  "TOTAL_ROWS", "PROCESSED_COUNT", "SUCCESS_COUNT", "FAIL_COUNT", "SKIP_COUNT",
  "TOTAL_STEPS", "EXECUTED_STEPS", "DURATION_SEC",
  "FOUND_ROW", "FOUND_COL", "LAST_BEFORE_IMG", "LAST_AFTER_IMG"
];
const GUARDABLE_TYPES = new Set(["fill", "fill_row", "fill_at", "focus", "cursor_at", "cursor_text", "read", "read_near", "wait_text", "wait_ready", "lookup", "send_email", "zip_files"]);
const PCOMM_KEYS = [
  "ENTER", "NEWLINE", "F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8", "F9", "F10", "F11", "F12",
  "F13", "F14", "F15", "F16", "F17", "F18", "F19", "F20", "F21", "F22", "F23", "F24",
  "TAB", "BACKTAB", "ERASEFIELD", "RESET", "PAGEUP", "PAGEDOWN",
  "UP", "DOWN", "LEFT", "RIGHT", "FIELDEXIT", "HOME", "END", "DELETE", "BACKSPACE", "SPACE"
];
const PROD_KEYWORDS = ["PROD", "LIVE", "PRODUCTION"];

const CMD_DEFS = [
  { type: "fill", cat: "input", label: "fill:", desc: "Smart Fill label / multi-slot + opsional Auto-Mark Before/After ([FILL_OK], [LAST_BEFORE_IMG], [LAST_AFTER_IMG])", hint: "Mendukung 1 field, Smart Sub-Fill multi-slot, teks multi-baris / SQL (\\n atau {NL}), serta Auto-Mark opsional (Off / After / Before & After auto-snap & auto save_img ke Excel). Output: [FILL_OK], [FILL_REASON], [FOUND_ROW], [FOUND_COL].", def: { label: "", value: "", dir: "right", slot: "1", line: "1", spec: "", field_exit: "no", erase: "yes", mark: "off", mark_style: "fill", save_before: "", save_after: "", slots: [] } },
  { type: "fill_row", cat: "input", label: "fill_row:", desc: "Cari baris subfile (Auto-Scroll PageDown/PageUp 2-arah) -> isi kotak input + opsional Auto-Mark Before/After", hint: "Mencari 1 bentang teks (1 atau 2+ kolom sejajar, spasi fleksibel) pada subfile dengan Auto-Scroll 2-arah (Auto Down -> Up / Down / Up / Top -> Down), mendukung Slot #, Exact Match, value kosong = fokus saja, serta Auto-Mark Before & After. Output: [FILL_OK], [FOUND_ROW], [FOUND_COL], [LAST_BEFORE_IMG], [LAST_AFTER_IMG].", def: { match: "", value: "", col: "", dir: "left", slot: "1", rows: "", spec: "", field_exit: "no", erase: "yes", scroll: "off", max_pages: "50", end: "Bottom", exact: "no", mark: "off", mark_target: "field", mark_style: "fill", save_before: "", save_after: "" } },
  { type: "read_near", cat: "read", label: "read_near:", desc: "Baca nilai field di dekat label (kanan/kiri/bawah) -> [VAR] ([READ_OK])", hint: "Membaca field/teks relatif terhadap label tanpa hafal koordinat. Output: [READ_OK], [READ_REASON].", def: { var: "VDATA", label: "", dir: "right", slot: "1", len: "20" } },
  { type: "fill_at", cat: "input", label: "fill_at:", desc: "Arahkan ke (baris, kolom) -> isi field + opsional Auto-Mark Before/After", hint: "Cocok untuk input baris subfile/tabel atau editor SQL (STRSQL, pakai \\n / {NL}). Mendukung Auto-Mark opsional (Off / After / Before & After auto-snap & auto save_img).", def: { row: "1", col: "1", value: "", spec: "", field_exit: "no", erase: "yes", mark: "off", mark_style: "fill", save_before: "", save_after: "" } },
  { type: "focus", cat: "input", label: "focus:", desc: "Taruh kursor di field tanpa hapus (cocok sebelum F4)", hint: "Meletakkan kursor di sebelah label tanpa menghapus isi field.", def: { label: "", dir: "right", slot: "1" } },
  { type: "cursor_at", cat: "input", label: "cursor_at:", desc: "Pindah kursor persis ke (baris, kolom) — support area protected/Joblog ([CURSOR_OK])", hint: "Memindahkan kursor langsung via SetCursorPos(baris, kolom) tanpa TAB, cocok untuk memilih baris teks/error di Joblog sebelum F1 atau F10. Output: [CURSOR_OK], [CURSOR_ROW], [CURSOR_COL], [CURSOR_REASON].", def: { row: "10", col: "5" } },
  { type: "cursor_text", cat: "input", label: "cursor_text:", desc: "Cari teks/kode error di layar (pisah '|' multi-target) -> taruh kursor di situ ([CURSOR_OK])", hint: "Mencari teks di layar (termasuk area protected Joblog, misal 'CPF|MCH') dan menaruh kursor tepat di atas teks tersebut tanpa TAB. Bisa pilih kemunculan ke-1 atau terakhir (last). Output: [CURSOR_OK], [CURSOR_ROW], [CURSOR_COL], [CURSOR_REASON].", def: { text: "CPF", rows: "4-20", occurrence: "1", offset_col: "0", case: "no" } },
  { type: "press", cat: "input", label: "press:", desc: "Tekan tombol fungsi/keyboard AS/400 (ENTER, F3, F4, F24...)", hint: "Mengirim tombol ke PC5250, menunggu OIA siap, lalu memperbarui [LAST_LINE24].", def: { key: "ENTER" } },
  { type: "type", cat: "input", label: "type:", desc: "Ketik teks di kursor aktif tanpa menghapus isi lama (support \\n / {NL} multi-baris)", hint: "Mengetik langsung di posisi kursor saat ini. Gunakan \\n atau {NL} untuk pindah ke baris input baru (5250 [newline], cocok untuk query SQL multi-baris).", def: { value: "" } },
  { type: "type_at", cat: "input", label: "type_at:", desc: "Ketik teks langsung di koordinat (baris, kolom) (support \\n / {NL} multi-baris)", hint: "Mengetik pada koordinat (baris 1-24, kolom 1-80) tanpa EraseEOF. Gunakan \\n atau {NL} untuk pindah baris baru (5250 [newline], misal di STRSQL).", def: { row: "1", col: "1", value: "" } },
  { type: "read", cat: "read", label: "read:", desc: "Baca teks layar (baris, kolom, panjang) -> [VAR]", hint: "Membaca teks 1-based mulai (baris, kolom) sepanjang N karakter ke variabel [VAR].", def: { var: "VDATA", row: "24", col: "3", len: "7" } },
  { type: "read_subfile", cat: "read", label: "read_subfile:", desc: "Sapu halaman subfile sampai teks akhir -> simpan ke sheet", hint: "Mengambil baris tabel berulang & menekan PAGEDOWN otomatis. Output: [SUBFILE_COUNT].", def: { rows: "8-18", cols: "KODE=5-15 | NAMA=17-45", end_text: "Bottom", max_pages: "50", out_sheet: "Subfile_Data", tag: "", out_file: "" } },
  { type: "wait_text", cat: "read", label: "wait_text:", desc: "Tunggu teks muncul (pisah '|' multi-target) -> [WAIT_MATCHED]", hint: "Menunggu salah satu teks muncul (timeout membeku saat PAUSE). Output: [WAIT_OK], [WAIT_MATCHED].", def: { text: "Selection", timeout: "10s" } },
  { type: "wait_ready", cat: "read", label: "wait_ready:", desc: "Tunggu sinyal OIA PC5250 siap input (ms)", hint: "Memastikan status OIA input ready & auto-reset inhibit. Output: [SCREEN_READY], [OIA_STATUS].", def: { timeout: "15000" } },
  { type: "sleep", cat: "read", label: "sleep:", desc: "Jeda waktu statis (detik, responsif terhadap PAUSE)", hint: "Menunggu N detik (dipecah 0.1s agar PAUSE & STOP merespons seketika).", def: { sec: "1" } },
  { type: "if", cat: "flow", label: "if / else", desc: "Percabangan kondisi bertingkat (AND / OR / NOT)", hint: "Mengevaluasi kartu kondisi; jalankan blok THEN jika True atau ELSE jika False.", def: { cond: 'exists("Selection")', condMode: "builder", condTree: { logic: "AND", not: false, items: [{ kind: "cond", not: false, left: "__SCREEN__", op: "exists", right: "Selection" }] }, thenSteps: [], elseSteps: [] } },
  { type: "while", cat: "flow", label: "while:", desc: "Perulangan 2 mode: Cepat (fast) / Monitoring (interval lama)", hint: "Mode Cepat memakai max_loop. Mode Monitoring menunggu lama dengan interval (10s/1m) & max_wait (1h/0=tanpa batas) dan tampil real-time di Tab Monitoring.", def: { cond: 'not exists("Selection")', condMode: "builder", condTree: { logic: "AND", not: false, items: [{ kind: "cond", not: true, left: "__SCREEN__", op: "exists", right: "Selection" }] }, mode: "fast", max_loop: "5", interval: "10s", max_wait: "1h", steps: [] } },
  { type: "do_while", cat: "flow", label: "do ... while:", desc: "Jalankan minimal 1x lalu ulangi (2 mode: Cepat / Monitoring)", hint: "Mengeksekusi blok dulu lalu cek kondisi. Mendukung Mode Cepat maupun Mode Monitoring berinterval.", def: { cond: "1 == 1", condMode: "builder", condTree: { logic: "AND", not: false, items: [{ kind: "cond", not: false, left: "1", op: "==", right: "1" }] }, mode: "fast", max_loop: "10", interval: "10s", max_wait: "1h", steps: [] } },
  { type: "lookup", cat: "flow", label: "lookup:", desc: "Cari data dari [TABLE] + ambil kolom -> [LOOKUP_OK]", hint: "Mencocokkan syarat (match) pada [TABLE] & mengambil kolom (get). Output: [LOOKUP_OK].", def: { table: "", matches: [{ col: "", val: "" }], gets: [{ col: "", var: "", defval: "" }] } },
  { type: "var", cat: "flow", label: "var:", desc: "Olahan nilai/variabel (pad0, datefmt, clean_num, substr, rumus)", hint: "Menghitung/memformat nilai ke variabel [VAR] (pad0, datefmt DDMMYY/CYYMMDD, clean_num, substr).", def: { var: "HASIL", op: "pad0", arg1: "[VAR]", arg2: "4", arg3: "", expr: "" } },
  { type: "call", cat: "flow", label: "call:", desc: "Panggil blok [SUB: NAMA] yang sudah dibuat", hint: "Menjalankan rangkaian langkah di dalam [SUB: NAMA] lalu kembali ke langkah berikutnya.", def: { sub: "" } },
  { type: "use_auth", cat: "flow", label: "use_auth:", desc: "Aktifkan profil kredensial dari brankas auth.enc", hint: "Mengisi [AUTH_PROFILE], [AUTH_USER], [AUTH_PASS] dari profil brankas (Write-Only).", def: { alias: "" } },
  { type: "save", cat: "out", label: "save:", desc: "Simpan nilai ke kolom Excel/CSV/TXT baris aktif", hint: "Menulis teks/variabel ke kolom output pada baris data yang sedang diproses.", def: { col: "STATUS", value: "BERHASIL" } },
  { type: "save_img", cat: "out", label: "save_img:", desc: "Sematkan gambar tangkapan layar ke sel Excel", hint: "Menyisipkan file gambar (misal [LAST_SNAP_IMG] atau [LAST_ERR_IMG]) ke kolom Excel.", def: { col: "BUKTI", value: "[LAST_SNAP_IMG]" } },
  { type: "mark", cat: "out", label: "mark:", desc: "Tandai blok/kotak merah (Field / Text / Coord) — menumpuk & otomatis kena di snap / snap_err", hint: "Pasang 1 atau banyak langkah mark: di atas snap: atau snap_err:. Mendukung 3 mode: Field by Label (memblok kotak input), Find Text/[VAR], dan Coordinate. Tidak mengubah file teks dump:. Gunakan mode Clear untuk bersihkan manual. Output: [LAST_MARK_COUNT].", def: { mode: "field", target: "", dir: "right", slot: "1", line: "1", text: "", rows: "", occurrence: "1", case: "no", row: "1", end_row: "", col: "1", len: "10", style: "fill", label: "", color: "", width: "" } },
  { type: "snap", cat: "out", label: "snap:", desc: "Tangkap layar PC5250 ke PNG (render warna 5250 / render klasik) -> [LAST_SNAP_IMG]", hint: "Mengikuti capture_mode di General Settings (default: render_color = warna 5250 lengkap aman saat minimized; render = hijau/merah klasik ringan), atau bisa di-override per langkah. Output: [LAST_SNAP_IMG].", def: { mode: "" } },
  { type: "snap_err", cat: "out", label: "snap_err:", desc: "Tangkap layar error ke PNG (+ dump txt) -> [LAST_ERR_IMG]", hint: "Menyimpan bukti error (render_color / render klasik) ke error_log_dir + dump teks. Output: [LAST_ERR_IMG], [HAS_ERROR].", def: { mode: "" } },
  { type: "dump", cat: "out", label: "dump:", desc: "Simpan teks layar (Single / Multi-Page Joblog & Spool) ke 1 file .txt -> [LAST_DUMP_FILE]", hint: "Mode Single: tangkap 1 layar aktif. Mode Multi-Page: otomatis gulir (PAGEDOWN / PAGEUP / ENTER) sampai Bottom / layar tidak berubah, buang overlap, dan filter opsional -> 1 file .txt utuh. Output: [LAST_DUMP_FILE] (masuk @DUMPS), [DUMP_PAGES], [DUMP_LINES], [DUMP_MATCH_COUNT].", def: { file: "dump_row_[ROW_INDEX].txt", pages: "", rows: "4-20", end: "Bottom", key: "PAGEDOWN", max_pages: "100", keep_header: "yes", dedup: "yes", filter: "" } },
  { type: "zip_files", cat: "out", label: "zip_files:", desc: "Kumpulkan file/token (@DUMPS, @ERRORS, @ARTIFACTS) jadi 1 ZIP -> [LAST_ZIP_FILE]", hint: "Membungkus banyak file runtime (termasuk file yang baru dibuat selama proses) menjadi 1 file .zip dengan batas max_mb.", def: { files: "@DUMPS; @ERRORS", out: "", max_mb: "10" } },
  { type: "send_email", cat: "out", label: "send_email:", desc: "Kirim / Draft email Outlook Web (OWA) + Auto-ZIP lampiran -> [MAIL_OK]", hint: "Kirim email lewat Outlook Web (M365 / On-Premise) saat proses berjalan atau di [END]. Masukkan [SUMMARY_TEXT] di body (pakai \\n untuk baris baru) agar ringkasan hasil otomatis masuk isi email. Mendukung @DUMPS, @ERRORS, @ARTIFACTS, Auto-ZIP. Output: [MAIL_OK], [MAIL_REASON], [MAIL_ATTACH_COUNT].", def: { profile: "", to: "", cc: "", bcc: "", subject: "Laporan RPA ([TIMESTAMP])", body: "Halo Tim,\\n\\nBerikut ringkasan hasil proses RPA:\\n\\n[SUMMARY_TEXT]", attach: "@DUMPS", zip: "yes", zip_name: "", max_mb: "10", only_if_files: "no", action: "send" } },
  { type: "log", cat: "out", label: "log:", desc: "Tulis catatan ke log harian & Live Log", hint: "Mencatat pesan informasi/debug ke log harian tanpa menghentikan proses.", def: { msg: "Memproses baris ke-[ROW_INDEX]..." } },
  { type: "pause", cat: "ui", label: "pause", desc: "Breakpoint: jeda total di titik ini sampai di-Resume", hint: "Menjeda eksekusi tepat pada langkah ini sampai tombol Resume atau SHIFT+F9 ditekan.", def: { msg: "" } },
  { type: "popup", cat: "ui", label: "popup:", desc: "Tampilkan kotak pesan 1 tombol OK ke layar", hint: "Menampilkan dialog informasi; proses lanjut setelah tombol OK ditekan.", def: { msg: "Proses selesai.", title: "Notifikasi RPA" } },
  { type: "ask", cat: "ui", label: "ask:", desc: "Dialog pilihan tombol ke operator -> [VAR]", hint: "Menampilkan pilihan tombol (misal LANJUT | STOP) & menyimpan pilihan ke [VAR].", def: { var: "PILIHAN", msg: "Lanjut atau stop?", buttons: "LANJUT | STOP", title: "Konfirmasi RPA" } },
  { type: "continue", cat: "flow", label: "continue", desc: "Lompat ke iterasi / baris data berikutnya", hint: "Mengakhiri putaran iterasi saat ini dan lanjut ke iterasi berikutnya.", def: {} },
  { type: "break", cat: "flow", label: "break", desc: "Keluar dari perulangan terdekat (while/do_while/[LOOP])", hint: "Menghentikan perulangan aktif saat ini dan lanjut ke langkah setelah blok loop.", def: {} },
  { type: "stop", cat: "flow", label: "stop", desc: "Hentikan TOTAL seluruh program RPA dari level mana pun", hint: "Menghentikan seluruh proses config secara bersih dari tingkat bersarang mana pun.", def: {} },
  { type: "close_session", cat: "ui", label: "close_session", desc: "Tutup komunikasi sesi emulator PC5250", hint: "Menghentikan komunikasi sesi PC5250 aktif.", def: {} }
];

// ==================== 19 UNIFIED CORE ACTIONS (4 CLEAR GROUPS) ====================
const UNIFIED_ACTIONS = [
  // Group 1: Input & 5250 (3)
  { id: "input", cat: "input", title: "Input", defaultType: "fill", modes: ["By Label", "Subfile Row", "Coordinate", "Current Cursor"], desc: "Ketik teks atau variabel ke layar 5250 (mendukung Multi-Slot, Auto-Scroll Subfile & Auto-Mark Before/After)", kw: "fill fill_row fill_at type type_at isi ketik subfile scroll label koordinat sql newline" },
  { id: "cursor", cat: "input", title: "Cursor", defaultType: "focus", modes: ["By Label", "Find Text", "Coordinate", "+ Then Press"], desc: "Pindahkan kursor ke field, teks, atau koordinat (termasuk area protected/Joblog) + opsional langsung tekan tombol", kw: "focus cursor_at cursor_text kursor pindah joblog f1 f4 then_press" },
  { id: "press", cat: "input", title: "Press Key", defaultType: "press", modes: ["ENTER / F1–F24", "Repeat ×N", "Wait After"], desc: "Tekan tombol AS/400 (ENTER, F3, F12, PageDown, Reset, Newline) dengan opsional ulangi ×N & tunggu teks", kw: "press tekan tombol enter f1 f3 f4 f12 f24 pagedown pageup reset newline repeat wait" },

  // Group 2: Read & Wait (3)
  { id: "read_screen", cat: "read", title: "Read Screen", defaultType: "read_near", modes: ["Near Label", "Coordinate", "Line 24", "Subfile Table"], desc: "Baca teks/angka/tabel subfile dari layar ke [VAR] atau sheet Excel dengan opsional pembersih angka (Clean)", kw: "read read_near read_subfile baca ambil teks baris 24 line24 subfile tabel clean num digits" },
  { id: "wait", cat: "read", title: "Wait", defaultType: "wait_text", modes: ["Text Appears", "Text Disappears", "Screen Ready", "Delay"], desc: "Tunggu teks muncul atau hilang (loading selesai), tunggu sinyal OIA siap, atau jeda waktu", kw: "wait_text wait_ready sleep tunggu muncul hilang disappear oia jeda delay detik" },
  { id: "dump", cat: "read", title: "Dump Text", defaultType: "dump", modes: ["Single Screen", "Multi-Page"], desc: "Simpan isi layar 24x80 (1 halaman atau multi-halaman Joblog/Spool) menjadi 1 file .txt rapi", kw: "dump teks layar txt joblog spool multipage multi-page" },

  // Group 3: Evidence, Data & Reports (7)
  { id: "mark", cat: "out", title: "Mark", defaultType: "mark", modes: ["By Label", "By Text", "By Coord", "Clear"], desc: "Pasang kotak/blok merah bukti perubahan (menumpuk rapi & otomatis ikut terpotret di Capture)", kw: "mark tandai merah kotak highlight bukti sebelum sesudah" },
  { id: "capture", cat: "out", title: "Capture", defaultType: "snap", modes: ["Normal", "Error + Dump", "Auto Excel Col"], desc: "Tangkap layar 5250 ke PNG (warna asli 5250 / klasik) dan opsional langsung tempel ke kolom Excel", kw: "snap snap_err screenshot foto layar bukti gambar png error save_col excel" },
  { id: "save_data", cat: "out", title: "Save Data", defaultType: "save", modes: ["Text / Value", "Embedded Image"], desc: "Simpan nilai teks/variabel atau sematkan gambar PNG ke kolom Excel/CSV/TXT pada baris aktif", kw: "save save_img simpan kolom excel hasil gambar bukti" },
  { id: "var", cat: "out", title: "Variable", defaultType: "var", modes: ["Pad0", "DateFmt", "Clean Num", "Formula"], desc: "Olahan nilai variabel [VAR]: tambah nol depan, format tanggal, bersihkan angka, potong teks, atau rumus", kw: "var variabel pad0 datefmt clean_num substr upper lower trim int float rumus hitung" },
  { id: "lookup", cat: "out", title: "Lookup Table", defaultType: "lookup", modes: ["Match & Get [TABLE]"], desc: "Cari nilai kecocokan di tabel referensi [TABLE] dan ambil kolom hasil ke [VAR]", kw: "lookup cari tabel referensi table match get" },
  { id: "mail_zip", cat: "out", title: "Email / Zip", defaultType: "send_email", modes: ["Send OWA", "Draft", "Zip Only"], desc: "Kirim/Draft email Outlook Web (OWA) dengan [SUMMARY_TEXT] & Auto-ZIP, atau bungkus file jadi ZIP saja", kw: "send_email zip_files email owa outlook lampiran zip summary laporan" },
  { id: "log", cat: "out", title: "Log", defaultType: "log", modes: ["Activity Log"], desc: "Catat pesan status atau informasi proses ke log harian & Live Log tanpa menghentikan RPA", kw: "log catatan aktivitas pesan debug" },

  // Group 4: Logic, Flow & Operator (6)
  { id: "if", cat: "flow", title: "If / Else", defaultType: "if", modes: ["AND / OR / NOT"], desc: "Percabangan kondisi visual bertingkat (cek exists teks layar, variabel, atau status [FILL_OK])", kw: "if else jika kondisi percabangan cek exists guard" },
  { id: "loop", cat: "flow", title: "Loop / Monitor", defaultType: "while", modes: ["Check-First", "Run-First", "Monitor"], desc: "Perulangan cepat berbatas putaran atau Mode Monitor berinterval lama yang tampil live di Tab Monitor", kw: "while do_while ulang loop monitor interval tunggu lama" },
  { id: "call", cat: "flow", title: "Call Sub", defaultType: "call", modes: ["Subflow [SUB]"], desc: "Panggil blok Subflow [SUB: NAMA] yang dapat dipakai ulang dari banyak tempat", kw: "call sub subflow subroutine panggil fungsi" },
  { id: "flow_ctrl", cat: "flow", title: "Flow Control", defaultType: "continue", modes: ["Next Row", "Break", "Pause", "Stop All", "Close"], desc: "Kontrol alur eksekusi: lanjut baris berikutnya, keluar loop, jeda breakpoint, stop total, atau tutup sesi", kw: "continue break pause stop close_session lompat baris keluar loop jeda henti tutup" },
  { id: "dialog", cat: "flow", title: "Operator Dialog", defaultType: "popup", modes: ["Info Notice", "Choice Buttons", "Input Text"], desc: "Tampilkan notifikasi OK, pilihan tombol, atau kotak ketik input operator ke [VAR]", kw: "popup ask dialog pesan konfirmasi pilihan input operator tombol ketik" },
  { id: "use_auth", cat: "flow", title: "Use Auth", defaultType: "use_auth", modes: ["Vault auth.enc"], desc: "Aktifkan profil kredensial aman ([AUTH_USER]/[AUTH_PASS]) dari brankas terenkripsi auth.enc", kw: "use_auth login password kredensial vault auth" }
];

function getStepModeFamily(s) {
  if (!s) return null;
  const t = s.type;
  if (["fill", "fill_row", "fill_at", "type_at", "type"].includes(t)) {
    return {
      label: "Input Target",
      current: t,
      options: [
        { key: "fill", label: "By Label (Smart Fill)" },
        { key: "fill_row", label: "Subfile Row (Auto-Scroll)" },
        { key: "fill_at", label: "Coordinate (Row, Col)" },
        { key: "type_at", label: "Type at Coordinate (No Erase)" },
        { key: "type", label: "Current Cursor (Direct Type)" }
      ]
    };
  }
  if (["focus", "cursor_text", "cursor_at"].includes(t)) {
    return {
      label: "Cursor Target",
      current: t,
      options: [
        { key: "focus", label: "By Label (Input Field)" },
        { key: "cursor_text", label: "Find Text on Screen" },
        { key: "cursor_at", label: "Exact Coordinate (Row, Col)" }
      ]
    };
  }
  if (["read_near", "read", "read_subfile"].includes(t)) {
    const isL24 = (t === "read" && String(s.row || "") === "24" && String(s.col || "1") === "1" && Number(s.len || 80) >= 70);
    return {
      label: "Read Mode",
      current: isL24 ? "read_line24" : t,
      options: [
        { key: "read_near", label: "Near Label" },
        { key: "read", label: "Coordinate (Row, Col, Len)" },
        { key: "read_line24", label: "Line 24 (Message Bar)" },
        { key: "read_subfile", label: "Subfile Table → Sheet" }
      ]
    };
  }
  if (["wait_text", "wait_ready", "sleep"].includes(t)) {
    const cur = t === "wait_text" ? (String(s.mode || "").toLowerCase() === "disappear" ? "wait_text_disappear" : "wait_text_appear") : t;
    return {
      label: "Wait Mode",
      current: cur,
      options: [
        { key: "wait_text_appear", label: "Text Appears" },
        { key: "wait_text_disappear", label: "Text Disappears" },
        { key: "wait_ready", label: "Screen Ready (OIA)" },
        { key: "sleep", label: "Fixed Delay (Sec)" }
      ]
    };
  }
  if (["snap", "snap_err"].includes(t)) {
    return {
      label: "Capture Type",
      current: t,
      options: [
        { key: "snap", label: "Normal Screenshot (PNG)" },
        { key: "snap_err", label: "Error Screenshot + Dump TXT" }
      ]
    };
  }
  if (["save", "save_img"].includes(t)) {
    return {
      label: "Save Type",
      current: t,
      options: [
        { key: "save", label: "Text / Value → Column" },
        { key: "save_img", label: "Embedded Image (PNG) → Cell" }
      ]
    };
  }
  if (["send_email", "zip_files"].includes(t)) {
    return {
      label: "Output Action",
      current: t,
      options: [
        { key: "send_email", label: "Send / Draft Email (OWA)" },
        { key: "zip_files", label: "Create ZIP Archive Only" }
      ]
    };
  }
  if (["while", "do_while"].includes(t)) {
    const isMon = String(s.mode || "fast").toLowerCase() === "monitor";
    const cur = `${t}_${isMon ? "monitor" : "fast"}`;
    return {
      label: "Loop Strategy",
      current: cur,
      options: [
        { key: "while_fast", label: "Check-First Loop (Fast)" },
        { key: "do_while_fast", label: "Run-First Loop (Fast)" },
        { key: "while_monitor", label: "Check-First Monitor (Long Wait)" },
        { key: "do_while_monitor", label: "Run-First Monitor (Long Wait)" }
      ]
    };
  }
  if (["continue", "break", "pause", "stop", "close_session"].includes(t)) {
    return {
      label: "Flow Action",
      current: t,
      options: [
        { key: "continue", label: "Next Row / Iteration (continue)" },
        { key: "break", label: "Break Out of Loop (break)" },
        { key: "pause", label: "Pause / Breakpoint (pause)" },
        { key: "stop", label: "STOP Entire Process (stop)" },
        { key: "close_session", label: "Close 5250 Session" }
      ]
    };
  }
  if (["popup", "ask"].includes(t)) {
    const cur = t === "popup" ? "popup" : (String(s.input || "no").toLowerCase() === "yes" ? "ask_input" : "ask_choice");
    return {
      label: "Dialog Type",
      current: cur,
      options: [
        { key: "popup", label: "Info Notice (OK Button)" },
        { key: "ask_choice", label: "Choice Buttons → [VAR]" },
        { key: "ask_input", label: "Text Input Box → [VAR]" }
      ]
    };
  }
  return null;
}

function switchStepUnifiedMode(s, newModeKey) {
  if (!s || !newModeKey) return s;
  const oldType = s.type;
  const preserved = {
    disabled: s.disabled,
    breakpoint: s.breakpoint,
    _collapsed: s._collapsed
  };
  const keepMark = (dst, src) => {
    ["mark", "mark_style", "mark_target", "mark_label", "label_before", "label_after", "save_before", "save_after", "erase", "field_exit", "spec"].forEach(k => {
      if (src[k] !== undefined && src[k] !== "") dst[k] = src[k];
    });
  };

  if (["fill", "fill_row", "fill_at", "type_at", "type"].includes(newModeKey)) {
    const oldSnap = { ...s };
    const val = s.value || "";
    const lbl = s.label || s.match || "";
    const row = s.row || "1", col = s.col || "1", rows = s.rows || "";
    const def = CMD_DEFS.find(d => d.type === newModeKey)?.def || {};
    Object.keys(s).forEach(k => delete s[k]);
    Object.assign(s, { type: newModeKey }, JSON.parse(JSON.stringify(def)), preserved);
    s.value = val;
    if (newModeKey === "fill") { s.label = lbl; if (rows) s.rows = rows; keepMark(s, oldSnap); }
    if (newModeKey === "fill_row") { s.match = lbl; if (rows) s.rows = rows; keepMark(s, oldSnap); }
    if (newModeKey === "fill_at") { s.row = row; s.col = col; keepMark(s, oldSnap); }
    if (newModeKey === "type_at") { s.row = row; s.col = col; }
    return s;
  }
  if (["focus", "cursor_text", "cursor_at"].includes(newModeKey)) {
    const txt = s.label || s.text || "";
    const tp = s.then_press || "";
    const rows = s.rows || "";
    const def = CMD_DEFS.find(d => d.type === newModeKey)?.def || {};
    Object.keys(s).forEach(k => delete s[k]);
    Object.assign(s, { type: newModeKey }, JSON.parse(JSON.stringify(def)), preserved);
    if (newModeKey === "focus") { s.label = txt; if (rows) s.rows = rows; }
    if (newModeKey === "cursor_text") { s.text = txt || "CPF"; if (rows) s.rows = rows; }
    if (tp) s.then_press = tp;
    return s;
  }
  if (["read_near", "read", "read_line24", "read_subfile"].includes(newModeKey)) {
    const v = s.var || "VDATA";
    const cl = s.clean || "";
    const realType = newModeKey === "read_line24" ? "read" : newModeKey;
    const def = CMD_DEFS.find(d => d.type === realType)?.def || {};
    Object.keys(s).forEach(k => delete s[k]);
    Object.assign(s, { type: realType }, JSON.parse(JSON.stringify(def)), preserved);
    if (realType !== "read_subfile") { s.var = v; if (cl) s.clean = cl; }
    if (newModeKey === "read_line24") { s.row = "24"; s.col = "1"; s.len = "80"; if (!s.var || s.var === "VDATA") s.var = "VLINE24"; }
    return s;
  }
  if (["wait_text_appear", "wait_text_disappear", "wait_ready", "sleep"].includes(newModeKey)) {
    const txt = s.text || "Selection";
    const tout = s.timeout || "10s";
    const realType = newModeKey.startsWith("wait_text") ? "wait_text" : newModeKey;
    const def = CMD_DEFS.find(d => d.type === realType)?.def || {};
    Object.keys(s).forEach(k => delete s[k]);
    Object.assign(s, { type: realType }, JSON.parse(JSON.stringify(def)), preserved);
    if (realType === "wait_text") {
      s.text = txt;
      s.timeout = tout;
      s.mode = newModeKey === "wait_text_disappear" ? "disappear" : "";
    }
    return s;
  }
  if (["snap", "snap_err"].includes(newModeKey)) {
    s.type = newModeKey;
    return s;
  }
  if (["save", "save_img"].includes(newModeKey)) {
    s.type = newModeKey;
    if (newModeKey === "save_img" && (!s.value || s.value === "BERHASIL")) s.value = "[LAST_SNAP_IMG]";
    if (newModeKey === "save" && s.value === "[LAST_SNAP_IMG]") s.value = "BERHASIL";
    return s;
  }
  if (["send_email", "zip_files"].includes(newModeKey)) {
    const fl = s.attach || s.files || "@DUMPS; @ERRORS";
    const mb = s.max_mb || "10";
    const def = CMD_DEFS.find(d => d.type === newModeKey)?.def || {};
    Object.keys(s).forEach(k => delete s[k]);
    Object.assign(s, { type: newModeKey }, JSON.parse(JSON.stringify(def)), preserved);
    if (newModeKey === "send_email") s.attach = fl; else s.files = fl;
    s.max_mb = mb;
    return s;
  }
  if (["while_fast", "do_while_fast", "while_monitor", "do_while_monitor"].includes(newModeKey)) {
    s.type = newModeKey.startsWith("do_while") ? "do_while" : "while";
    s.mode = newModeKey.endsWith("_monitor") ? "monitor" : "fast";
    if (s.mode === "monitor") {
      s.max_loop = "0";
      if (!s.interval) s.interval = "10s";
      if (!s.max_wait) s.max_wait = "1h";
    } else if (!s.max_loop || s.max_loop === "0") {
      s.max_loop = s.type === "do_while" ? "10" : "5";
    }
    return s;
  }
  if (["continue", "break", "pause", "stop", "close_session"].includes(newModeKey)) {
    const note = s.msg || "";
    Object.keys(s).forEach(k => delete s[k]);
    Object.assign(s, { type: newModeKey }, preserved);
    if (newModeKey === "pause") s.msg = note;
    return s;
  }
  if (["popup", "ask_choice", "ask_input"].includes(newModeKey)) {
    const msg = s.msg || "Masukkan informasi / konfirmasi:";
    const title = s.title || "Konfirmasi RPA";
    const v = s.var || "INPUT_OP";
    const btns = s.buttons || "LANJUT | STOP";
    const defv = s.default || "";
    Object.keys(s).forEach(k => delete s[k]);
    if (newModeKey === "popup") {
      Object.assign(s, { type: "popup", msg, title }, preserved);
    } else if (newModeKey === "ask_input") {
      Object.assign(s, { type: "ask", var: v, msg, title, input: "yes", default: defv }, preserved);
    } else {
      Object.assign(s, { type: "ask", var: v, msg, title, buttons: btns, input: "no" }, preserved);
    }
    return s;
  }
  return s;
}

function getStepUnifiedMeta(s) {
  const t = s?.type || "";
  const pills = [];
  let badge = t.toUpperCase();
  let catCls = "cat-flow";
  let summary = "";

  const pushMarkPills = () => {
    const mk = String(s.mark || "off").toLowerCase();
    if (mk === "before_after") pills.push({ txt: "Mark B/A", hi: true });
    else if (mk === "after") pills.push({ txt: "Mark After", hi: true });
    if (s.save_before || s.save_after) pills.push({ txt: `→ ${[s.save_before, s.save_after].filter(Boolean).join("/")}`, hi: false });
  };

  if (t === "fill") {
    catCls = "cat-input";
    const isMulti = Array.isArray(s.slots) && s.slots.length > 0;
    badge = isMulti ? `INPUT · Multi (${s.slots.length})` : "INPUT · Label";
    summary = isMulti ? `"${s.label || ""}" (${s.slots.length} slots)` : `"${s.label || ""}" = ${s.value || ""}`;
    if (s.rows) pills.push({ txt: `Rows ${s.rows}` });
    if (s.field_exit === "yes") pills.push({ txt: "FieldExit" });
    pushMarkPills();
  } else if (t === "fill_row") {
    catCls = "cat-input";
    badge = "INPUT · Subfile";
    summary = `"${s.match || ""}" = ${s.value || "(focus)"}`;
    const sc = String(s.scroll || "off").toLowerCase();
    if (sc && sc !== "off") pills.push({ txt: `Scroll ${sc === "top_down" ? "Top→Down" : sc.toUpperCase()}`, hi: true });
    if (s.key_down || s.key_up) pills.push({ txt: `${s.key_down || "PGDN"}/${s.key_up || "PGUP"}` });
    if (s.scroll_sub) pills.push({ txt: `After: ${s.scroll_sub}`, hi: true });
    if (s.exact === "yes") pills.push({ txt: "Exact" });
    pushMarkPills();
  } else if (t === "fill_at") {
    catCls = "cat-input";
    badge = "INPUT · Coord";
    summary = `(${s.row || 1}, ${s.col || 1}) = ${s.value || ""}`;
    pushMarkPills();
  } else if (t === "type") {
    catCls = "cat-input";
    badge = "INPUT · Cursor";
    summary = `"${s.value || ""}"`;
  } else if (t === "type_at") {
    catCls = "cat-input";
    badge = "INPUT · Type Coord";
    summary = `(${s.row || 1}, ${s.col || 1}) "${s.value || ""}"`;
  } else if (t === "focus") {
    catCls = "cat-input";
    badge = "CURSOR · Label";
    summary = `"${s.label || ""}"`;
    if (s.then_press) pills.push({ txt: `+ ${String(s.then_press).toUpperCase()}`, hi: true });
  } else if (t === "cursor_text") {
    catCls = "cat-input";
    badge = "CURSOR · Text";
    summary = `"${s.text || ""}"`;
    if (s.then_press) pills.push({ txt: `+ ${String(s.then_press).toUpperCase()}`, hi: true });
  } else if (t === "cursor_at") {
    catCls = "cat-input";
    badge = "CURSOR · Coord";
    summary = `(${s.row || 1}, ${s.col || 1})`;
    if (s.then_press) pills.push({ txt: `+ ${String(s.then_press).toUpperCase()}`, hi: true });
  } else if (t === "press") {
    catCls = "cat-input";
    badge = "PRESS";
    summary = String(s.key || "ENTER").toUpperCase();
    const rep = parseInt(String(s.repeat || "1"), 10);
    if (!isNaN(rep) && rep > 1) pills.push({ txt: `×${rep}`, hi: true });
    if (s.wait) pills.push({ txt: `Wait "${String(s.wait).slice(0, 18)}"`, hi: true });
  } else if (t === "read_near") {
    catCls = "cat-read";
    badge = "READ · Label";
    summary = `[${s.var || ""}] ← "${s.label || ""}"`;
    if (s.clean) pills.push({ txt: `Clean: ${s.clean}`, hi: true });
  } else if (t === "read") {
    catCls = "cat-read";
    const isL24 = (String(s.row || "") === "24" && String(s.col || "1") === "1" && Number(s.len || 80) >= 70);
    badge = isL24 ? "READ · Line 24" : "READ · Coord";
    summary = `[${s.var || ""}] ← (${s.row || 1},${s.col || 1}, len ${s.len || 10})`;
    if (s.clean) pills.push({ txt: `Clean: ${s.clean}`, hi: true });
  } else if (t === "read_subfile") {
    catCls = "cat-read";
    badge = "READ · Subfile";
    summary = `Rows ${s.rows || "8-18"} → ${s.out_sheet || "Subfile_Data"}`;
  } else if (t === "wait_text") {
    catCls = "cat-read";
    const isDis = String(s.mode || "").toLowerCase() === "disappear";
    badge = isDis ? "WAIT · Disappear" : "WAIT · Appears";
    summary = `"${s.text || ""}"`;
    if (s.timeout) pills.push({ txt: String(s.timeout) });
  } else if (t === "wait_ready") {
    catCls = "cat-read";
    badge = "WAIT · OIA Ready";
    summary = String(s.timeout || "15s");
  } else if (t === "sleep") {
    catCls = "cat-read";
    badge = "WAIT · Delay";
    summary = String(s.sec || "1s");
  } else if (t === "dump") {
    catCls = "cat-read";
    const isMulti = ["all", "multi", "multi-page", "multipage"].includes(String(s.pages || "").toLowerCase());
    badge = isMulti ? "DUMP · Multi-Page" : "DUMP · Single";
    summary = s.file || "dump.txt";
    if (isMulti) pills.push({ txt: String(s.key || "PAGEDOWN").toUpperCase() });
  } else if (t === "mark") {
    catCls = "cat-out";
    badge = `MARK · ${String(s.mode || "field").toUpperCase()}`;
    summary = s.mode === "clear" ? "Clear queued marks" : (s.target || s.text || `(${s.row || 1},${s.col || 1})`);
  } else if (t === "snap" || t === "snap_err") {
    catCls = t === "snap_err" ? "cat-danger" : "cat-out";
    badge = t === "snap_err" ? "CAPTURE · Error" : "CAPTURE";
    summary = s.mode === "render" ? "Classic Render" : (s.mode === "render_color" ? "5250 Color" : "Auto (Settings)");
    if (s.save_col) pills.push({ txt: `→ ${s.save_col}`, hi: true });
  } else if (t === "save" || t === "save_img") {
    catCls = "cat-out";
    badge = t === "save_img" ? "SAVE · Image" : "SAVE · Value";
    summary = `${s.col || ""} = ${s.value || ""}`;
  } else if (t === "var") {
    catCls = "cat-out";
    badge = "VARIABLE";
    summary = `[${s.var || ""}] = ${s.op || "expr"}`;
  } else if (t === "lookup") {
    catCls = "cat-out";
    badge = "LOOKUP";
    summary = `[${s.table || ""}]`;
  } else if (t === "send_email") {
    catCls = "cat-out";
    badge = (s.action === "draft") ? "EMAIL · Draft" : "EMAIL · OWA";
    summary = `→ ${s.to || ""}`;
    if (s.zip !== "no") pills.push({ txt: "Auto-ZIP" });
  } else if (t === "zip_files") {
    catCls = "cat-out";
    badge = "ZIP FILES";
    summary = s.files || "@DUMPS";
  } else if (t === "log") {
    catCls = "cat-out";
    badge = "LOG";
    summary = `"${s.msg || ""}"`;
  } else if (t === "if") {
    catCls = "cat-flow";
    badge = "IF / ELSE";
    summary = `(${s.cond || ""})`;
  } else if (t === "while" || t === "do_while") {
    catCls = "cat-flow";
    const isMon = String(s.mode || "fast").toLowerCase() === "monitor";
    badge = isMon ? "LOOP · Monitor" : (t === "do_while" ? "LOOP · Run-First" : "LOOP · Check-First");
    summary = `(${s.cond || ""})`;
    pills.push({ txt: isMon ? `Every ${s.interval || "10s"}` : `Max ${s.max_loop || 5}`, hi: isMon });
  } else if (t === "call") {
    catCls = "cat-flow";
    badge = "CALL SUB";
    summary = `→ ${s.sub || ""}`;
  } else if (t === "use_auth") {
    catCls = "cat-flow";
    badge = "USE AUTH";
    summary = s.alias || "";
  } else if (t === "continue") {
    catCls = "cat-flow";
    badge = "NEXT ROW";
    summary = "Continue to next iteration";
  } else if (t === "break") {
    catCls = "cat-flow";
    badge = "BREAK LOOP";
    summary = "Exit current loop";
  } else if (t === "pause") {
    catCls = "cat-out";
    badge = "PAUSE";
    summary = s.msg || "Wait for Resume";
  } else if (t === "stop") {
    catCls = "cat-danger";
    badge = "STOP ALL";
    summary = "Terminate workflow cleanly";
  } else if (t === "close_session") {
    catCls = "cat-danger";
    badge = "CLOSE SESSION";
    summary = "Disconnect 5250 emulator";
  } else if (t === "popup") {
    catCls = "cat-flow";
    badge = "DIALOG · Info";
    summary = `"${s.msg || ""}"`;
  } else if (t === "ask") {
    catCls = "cat-flow";
    const isInp = String(s.input || "no").toLowerCase() === "yes";
    badge = isInp ? "DIALOG · Input" : "DIALOG · Choice";
    summary = `[${s.var || ""}] ← "${s.msg || ""}"`;
  } else {
    summary = s.raw || "";
  }

  return { badge, catCls, summary, pills };
}

function renderStepModeBarHTML(s, defLabel) {
  const fam = getStepModeFamily(s);
  if (!fam) return "";
  const opts = fam.options.map(o => `<option value="${escAttr(o.key)}" ${o.key === fam.current ? "selected" : ""}>${escAttr(o.label)}</option>`).join("");
  return `<div class="step-mode-bar">
    <div class="step-mode-bar-left">
      <span class="step-mode-bar-lbl">${escAttr(fam.label)}</span>
      <select data-mode-switch="1" title="Ganti sub-mode aksi ini langsung tanpa hapus kartu (nilai bersama otomatis dipertahankan)">${opts}</select>
    </div>
    <span class="step-mode-dsl-tag">${escAttr(defLabel || s.type)}</span>
  </div>`;
}

let cfgObj = null, configFilesList = [], authAliasList = [], mailProfilesCache = [];
let activeSection = "setup", activeMainTab = "run", rightDrawerOpen = true;
let excelMetaCache = null, excelColsCache = [], chipsCollapsed = true;
let lastFocusedInput = null, paletteTargetList = null, activePickerTarget = null;
let screenLines = [], screenFields = [], screenCandidates = [], scannedGroups = [];
let hoverFieldIdx = null, hoveredSlotKey = "", rawFieldListCollapsed = false;
let dragStart = null, dragEnd = null, isDragging = false;
let runnerPollTimer = null, serializeDebounceTimer = null;
let draggedRef = null, dragAutoScrollRaf = null, lastDragClientY = null;
let manualEditorDirty = false, modDirty = false, detectedSessions = [], batchQueue = [];
let scheduleTimer = null, scheduleTargetHM = "", lastAlertSeqSeen = 0;
let snippetsCache = [], lastRunnerLogs = [], activeLogFilter = "all", stepSearchQuery = "";
let isRunnerActive = false, pauseInFlight = false;
let activeDebugJobId = null, currentDebugHitPath = "", monitorPollTimer = null;
let selectedMonJobId = "", monJobLogsCache = [], activeMonLogFilter = "all";
let multiJobRows = [], schedulesCache = [], schModalEntries = [];
let busySessionsSet = new Set(), busySessionsMap = {}, lastMonJobsArr = [], authDirty = false, primaryJobRunning = false;
let pickerInteractMode = "pick", termRecordMode = false, termColorMode = false, pickerFullscreen = false;
let termCursorRow = 1, termCursorCol = 1, screenColorRows = [], termBusy = false, termTypeBuf = "", termTypeTimer = null;
let termActionQueue = [], termQueueRunning = false, termQueueDrainResolvers = [], termGridCellEls = [], termLastCursorEl = null;
const TERM_LOCAL_FAST_KEYS = new Set(["UP", "DOWN", "LEFT", "RIGHT", "TAB", "BACKTAB", "BACKSPACE", "DELETE", "HOME", "END", "ERASEFIELD", "FIELDEXIT", "NEWLINE", "SPACE"]);
let termRecLastStep = null, termRecFieldKey = "", termRecLastHint = null, termRecRenderRaf = null, wasDebugJobRunning = false, lastRefreshedDebugJobId = "";
let termRecordPaused = false, recFillMode = "auto", recMarkMode = "off", recMarkPickActive = false;
let sfCols = [], sfDragStart = null, sfDragEnd = null, sfDragging = false;
let varAcActiveInput = null, varAcItems = [], varAcSelIdx = 0, varAcStartPos = -1;
let designerWorkspaceMode = "design"; // "design" | "debug"
let compactCardsMode = false;
let hideDisabledSteps = false;
let wbBottomTab = "vars", wbVarsMap = {}, wbPrevVarsMap = {}, wbChangedKeys = new Set();
let activeRunSubTab = "single", activeMonSubTab = "live", activeAssetSubTab = "credentials";

/* ==================== UNDO / REDO STACK (30 SNAPSHOTS) ==================== */
let undoStack = [], redoStack = [], isApplyingHistory = false;
function snapshotCfg() { return JSON.stringify(cfgObj); }
function pushUndoSnapshot() {
  if (!cfgObj || isApplyingHistory) return;
  const snap = snapshotCfg();
  if (undoStack.length && undoStack[undoStack.length - 1] === snap) return;
  undoStack.push(snap);
  if (undoStack.length > 30) undoStack.shift();
  redoStack = [];
  markModDirty(true);
}
function undoDesigner() {
  if (!undoStack.length) { toast("Tidak ada perubahan untuk di-Undo."); return; }
  redoStack.push(snapshotCfg());
  const prev = undoStack.pop();
  isApplyingHistory = true;
  cfgObj = JSON.parse(prev);
  isApplyingHistory = false;
  clearPickerTarget(); renderAllDesigner(); markModDirty(true);
  toast("Undo diterapkan.");
}
function redoDesigner() {
  if (!redoStack.length) { toast("Tidak ada perubahan untuk di-Redo."); return; }
  undoStack.push(snapshotCfg());
  const next = redoStack.pop();
  isApplyingHistory = true;
  cfgObj = JSON.parse(next);
  isApplyingHistory = false;
  clearPickerTarget(); renderAllDesigner(); markModDirty(true);
  toast("Redo diterapkan.");
}
function markModDirty(d) {
  modDirty = !!d;
  const b = document.getElementById("mod-dirty-badge");
  if (b) b.style.display = modDirty ? "inline-block" : "none";
  syncAllButtonStates();
}

/* ==================== DURATION PICKER (ANTI-TYPO) ==================== */
function parseDurationToParts(raw, defNum = 10, defUnit = "s", allowUnlimited = false) {
  const s = String(raw ?? "").trim().toLowerCase();
  if (allowUnlimited && (s === "" || s === "0" || s === "0s" || s === "0m" || s === "0h" || s === "unlimited")) {
    return { num: "", unit: "0" };
  }
  const m = s.match(/^([0-9]+(?:\.[0-9]+)?)\s*(ms|s|m|h|d)?$/);
  if (m) {
    const n = m[1];
    const u = m[2] || defUnit;
    if (allowUnlimited && parseFloat(n) <= 0) return { num: "", unit: "0" };
    return { num: n, unit: u };
  }
  return { num: String(defNum), unit: defUnit };
}

function formatDurationFromParts(num, unit) {
  if (unit === "0") return "0";
  const nStr = String(num ?? "").trim();
  const nVal = parseFloat(nStr);
  const safeN = (!isNaN(nVal) && nVal > 0) ? String(nVal) : "1";
  return safeN + unit;
}

function renderDurationPickerHTML(key, rawVal, opts = {}) {
  const defNum = opts.defNum ?? 10;
  const defUnit = opts.defUnit || "s";
  const allowUnlimited = !!opts.allowUnlimited;
  const units = opts.units || ["ms", "s", "m", "h", "d"];
  const presets = opts.presets || [];
  const label = opts.label || "Duration";
  const { num, unit } = parseDurationToParts(rawVal, defNum, defUnit, allowUnlimited);
  const unitLabels = { ms: "ms", s: "sec", m: "min", h: "hr", d: "day" };
  const isUnl = allowUnlimited && unit === "0";
  const optHtml = (allowUnlimited ? `<option value="0" ${isUnl ? "selected" : ""}>&#8734; Unlimited</option>` : "") +
    units.map(u => `<option value="${u}" ${unit === u ? "selected" : ""}>${unitLabels[u] || u}</option>`).join("");
  const chipsHtml = presets.length
    ? `<div class="preset-chips">${presets.map(p => `<button type="button" class="preset-chip" data-dur-preset="${escAttr(p.val)}" data-dur-key="${escAttr(key)}">${escAttr(p.lbl)}</button>`).join("")}</div>`
    : "";
  return `<div>
    <label>${label}</label>
    <div class="dur-picker" data-dur-wrap="${escAttr(key)}">
      <input type="number" step="any" min="0" data-dur-num="${escAttr(key)}" value="${isUnl ? "" : escAttr(num)}" placeholder="${isUnl ? "∞" : String(defNum)}" ${isUnl ? "disabled" : ""}>
      <select data-dur-unit="${escAttr(key)}" title="Satuan durasi: ms = milidetik | sec = detik | min = menit | hr = jam | day = hari | Unlimited = tanpa batas waktu">${optHtml}</select>
    </div>
    ${chipsHtml}
  </div>`;
}

function wireDurationPickers(container, stepObj, onChangeCb) {
  container.querySelectorAll("[data-dur-wrap]").forEach(wrap => {
    const k = wrap.dataset.durWrap;
    const numEl = wrap.querySelector(`[data-dur-num="${k}"]`);
    const unitEl = wrap.querySelector(`[data-dur-unit="${k}"]`);
    if (!numEl || !unitEl) return;
    const syncVal = (full = false) => {
      const u = unitEl.value;
      if (u === "0") {
        numEl.disabled = true;
        numEl.value = "";
        numEl.placeholder = "∞";
        stepObj[k] = "0";
      } else {
        numEl.disabled = false;
        if (!numEl.value) numEl.value = "1";
        stepObj[k] = formatDurationFromParts(numEl.value, u);
      }
      onChangeCb(full);
    };
    numEl.addEventListener("input", () => syncVal(false));
    unitEl.addEventListener("change", () => { pushUndoSnapshot(); syncVal(true); });
  });
  container.querySelectorAll("[data-dur-preset]").forEach(btn => {
    btn.addEventListener("click", () => {
      const k = btn.dataset.durKey;
      const pv = btn.dataset.durPreset;
      pushUndoSnapshot();
      stepObj[k] = pv;
      renderEditor();
      onAfterStepChange(true);
    });
  });
}

/* ==================== CENTRALIZED SMART BUTTON STATE ENGINE ==================== */
function syncAllButtonStates() {
  const setDis = (id, dis) => { const el = document.getElementById(id); if (el) el.disabled = !!dis; };

  // 1. Run (Single)
  const srcMode = document.querySelector('input[name="runSrc"]:checked')?.value || "file";
  const cfgPath = document.getElementById("run-cfg-select")?.value || "";
  const hasWorkflow = srcMode === "designer" ? !!cfgObj : !!cfgPath;
  const runSess = (document.getElementById("run-session")?.value || "A").toUpperCase();
  const isRunSessBusy = runSess !== "AUTO" && busySessionsSet.has(runSess);
  const useData = !!document.getElementById("run-use-data")?.checked;
  const dataMode = document.getElementById("run-data-mode")?.value || "excel";
  const excelPath = (document.getElementById("run-excel-path")?.value || "").trim();
  const inplace = !!document.getElementById("run-inplace")?.checked;
  const noneOutPath = (document.getElementById("run-none-out-path")?.value || "").trim();
  const outPath = useData
    ? (dataMode === "excel"
      ? (inplace ? excelPath : ((document.getElementById("run-out-path")?.value || "").trim() || excelPath))
      : ((document.getElementById("run-non-excel-out-path")?.value || "").trim() || excelPath))
    : noneOutPath;

  setDis("btn-edit-selected-cfg", !cfgPath);
  setDis("btn-validate", !hasWorkflow);
  setDis("btn-add-queue", !hasWorkflow);
  setDis("btn-start-run", !hasWorkflow || isRunSessBusy);
  setDis("btn-test-1row", !hasWorkflow || !useData || isRunSessBusy);
  setDis("btn-retry-failed", !hasWorkflow || !useData || isRunSessBusy);
  setDis("btn-pause-run", !primaryJobRunning || pauseInFlight);
  setDis("btn-stop-run", !primaryJobRunning);
  setDis("btn-preview-excel", !useData || dataMode !== "excel" || !excelMetaCache);
  setDis("btn-open-excel", !(lastKnownOutput || outPath));
  const openOutBtn = document.getElementById("btn-open-excel");
  if (openOutBtn) openOutBtn.style.display = (useData || lastKnownOutput || !!noneOutPath) ? "inline-flex" : "none";
  const schTime = (document.getElementById("run-schedule-time")?.value || "").trim();
  setDis("btn-schedule", !scheduleTimer && !schTime);

  // Session In-Use Guard Banner
  const busyBanner = document.getElementById("session-busy-banner");
  if (busyBanner) {
    if (isRunSessBusy) {
      const info = busySessionsMap[runSess] || {};
      busyBanner.textContent = `Session ${runSess} is currently busy (${info.name || info.job_id || "Active Job"}). Choose another session or AUTO (Launch New .ws / .hod).`;
      busyBanner.style.display = "block";
    } else {
      busyBanner.style.display = "none";
      busyBanner.textContent = "";
    }
  }

  // Batch Queue & Multi-Job
  setDis("btn-q-seq", batchQueue.length < 1);
  setDis("btn-q-par", batchQueue.length < 2);
  setDis("btn-q-clr", batchQueue.length < 1);
  const validMj = multiJobRows.filter(r => r.config_path);
  setDis("btn-mj-seq", validMj.length < 1);
  setDis("btn-mj-par", validMj.length < 2);

  // 2. Designer
  setDis("btn-undo", undoStack.length === 0);
  setDis("btn-redo", redoStack.length === 0);
  const safeModName = cleanConfigName(cfgObj?.name || "");
  setDis("btn-save-mod", !safeModName || (!modDirty && !!cfgObj?.filePath));
  setDis("btn-del-mod", !cfgObj?.filePath);
  setDis("btn-apply-manual", !manualEditorDirty);
  setDis("btn-reset-manual", !manualEditorDirty);

  // Screen Picker & Live Terminal action buttons
  const pickSess = (document.getElementById("pick-session")?.value || "A").toUpperCase();
  const isPickBusy = busySessionsSet.has(pickSess);
  setDis("btn-grab-screen", isPickBusy);
  setDis("btn-scan-screen", isPickBusy);
  setDis("btn-term-record", isPickBusy);
  const hasScreen = screenLines.length > 0;
  const hasSelection = !!(dragStart && dragEnd && hasScreen);
  const canInsertStep = !!getEffectiveTargetList();
  document.querySelectorAll('#picker-actions-body button').forEach(b => {
    const isTextInsert = (b.getAttribute("onclick") || "").includes("insertPickedToInput");
    const isScreenOnly = b.dataset.screenOnly === "1";
    if (isScreenOnly) b.disabled = !hasScreen || !canInsertStep;
    else b.disabled = !hasSelection || (!isTextInsert && !canInsertStep);
  });
  document.querySelectorAll('#term-keypad button').forEach(b => {
    if (b.id !== "btn-f13-toggle") b.disabled = isPickBusy || termBusy;
  });

  // 2B. Debug Workbench
  const bpCount = countAllBreakpoints(cfgObj);
  const varCount = Object.keys(wbVarsMap || {}).length;
  setDis("btn-wb-clear-bp", bpCount === 0);
  setDis("btn-wb-reset-vars", varCount === 0);
  setDis("btn-dbg-reset-vars", varCount === 0);
  const btnDbgReset = document.getElementById("btn-dbg-reset-vars");
  if (btnDbgReset) btnDbgReset.style.display = varCount > 0 ? "inline-flex" : "none";
  const dbgSess = (document.getElementById("dbg-session-sel")?.value || "A").toUpperCase();
  const wbStart = document.getElementById("btn-wb-start");
  if (wbStart && busySessionsSet.has(dbgSess)) wbStart.disabled = true;

  // 3. Monitor
  const activeJobsCnt = lastMonJobsArr.filter(j => j.running).length;
  const doneJobsCnt = lastMonJobsArr.filter(j => !j.running).length;
  setDis("btn-mon-stop-all", activeJobsCnt === 0);
  setDis("btn-mon-clear-done", doneJobsCnt === 0);

  // 4. Assets
  const ruleSel = document.getElementById("rules-select")?.value || "";
  setDis("btn-rules-save", !ruleSel);
  setDis("btn-auth-save", !authDirty && authRows.length === 0);
}

function escAttr(v) {
  return String(v ?? "")
    .replace(/&/g, "&amp;")
    .replace(/"/g, "&quot;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}
function escJsStr(v) {
  return String(v ?? "").replace(/\\/g, "\\\\").replace(/'/g, "\\'");
}
function cleanConfigName(raw) {
  return String(raw || "")
    .trim()
    .replace(/\.txt$/i, "")
    .replace(/[^A-Za-z0-9_\- ]+/g, "_")
    .replace(/^[ _]+|[ _]+$/g, "");
}
function closeModal(id) { document.getElementById(id).style.display = "none"; }
function openModal(id) { document.getElementById(id).style.display = "flex"; }
function toast(msg, isErr = false) {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.style.background = isErr ? "#7f1d1d" : "#064e3b";
  el.style.borderColor = isErr ? "#ef4444" : "#10b981";
  el.style.color = isErr ? "#fef2f2" : "#ecfdf5";
  el.style.display = "block";
  clearTimeout(window._tt);
  window._tt = setTimeout(() => { el.style.display = "none"; }, 4200);
}
async function api(url, data) {
  try {
    const opt = data !== undefined
      ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) }
      : { method: "GET" };
    const resp = await fetch(url, opt);
    const txt = await resp.text();
    try { return JSON.parse(txt); }
    catch (e) { return { status: "ERROR", msg: `Respon server tidak valid (HTTP ${resp.status}).` }; }
  } catch (err) {
    return { status: "ERROR", msg: `Koneksi ke server lokal terputus (${err.message}).` };
  }
}
function playBeep(kind = "done") {
  if (!document.getElementById("run-sound")?.checked) return;
  try {
    const ctx = new (window.AudioContext || window.webkitAudioContext)();
    const freqs = kind === "error" ? [320, 220] : (kind === "attention" ? [660, 880, 660] : [523, 659, 784]);
    freqs.forEach((f, i) => {
      const o = ctx.createOscillator(), g = ctx.createGain();
      o.frequency.value = f; g.gain.value = 0.08; o.connect(g); g.connect(ctx.destination);
      o.start(ctx.currentTime + i * 0.14); o.stop(ctx.currentTime + i * 0.14 + 0.12);
    });
  } catch (e) {}
}

function showSafetyGateModal(res, title = "Hasil Pre-Flight Safety Gate") {
  const titleEl = document.getElementById("validate-modal-title");
  if (titleEl) titleEl.textContent = title;
  let html = "";
  if (res.excel_locked) {
    html += `<div class="excel-lock-banner">&#9888; FILE EXCEL SEDANG DIBUKA! Tutup file Microsoft Excel tersebut terlebih dahulu sebelum menjalankan program agar proses berjalan aman dan hasil dapat tersimpan.</div>`;
  }
  (res.errors || []).forEach(e => {
    html += `<div style="padding:7px 10px;border-radius:6px;margin-top:6px;background:rgba(239,68,68,.15);border-left:3px solid var(--red);color:#fca5a5;"><b>[ERROR]</b> ${escAttr(e)}</div>`;
  });
  (res.warnings || []).forEach(w => {
    html += `<div style="padding:7px 10px;border-radius:6px;margin-top:6px;background:rgba(245,158,11,.15);border-left:3px solid var(--amber);color:#fde68a;"><b>[PERINGATAN]</b> ${escAttr(w)}</div>`;
  });
  (res.infos || []).forEach(i => {
    html += `<div style="padding:7px 10px;border-radius:6px;margin-top:6px;background:rgba(16,185,129,.15);border-left:3px solid var(--accent);color:#6ee7b7;"><b>[INFO]</b> ${escAttr(i)}</div>`;
  });
  if (!html) {
    html = `<div style="padding:7px 10px;border-radius:6px;background:rgba(16,185,129,.15);border-left:3px solid var(--accent);color:#6ee7b7;"><b>[AMAN]</b> Semua pemeriksaan lulus tanpa kendala.</div>`;
  }
  document.getElementById("validate-body").innerHTML = html;
  openModal("validate-modal");
}

function getSampleRowVars() {
  const vars = {};
  if (excelMetaCache) {
    const sh = document.getElementById("run-sheet-select")?.value || excelMetaCache.default_sheet;
    const cols = excelMetaCache.columns_by_sheet?.[sh] || [];
    const row0 = excelMetaCache.preview_by_sheet?.[sh]?.[0] || [];
    cols.forEach((c, i) => { vars[c] = row0[i] ?? ""; });
  }
  return vars;
}

function emptyCfgObject(name = "", filePath = "") {
  return {
    name, filePath,
    headers: {
      mode: "excel", emulator: "auto", session: "A", auto_launch: "no", ws_profile: "", window_state: "MIN", launch_timeout: "20", auto_close: "no",
      source_path: "data\\data.xlsx", source_sheet: "", output_path: "data\\data.xlsx", output_sheet: "", auth_path: "spv\\auth.enc",
      log_dir: "logs\\activity", capture_log_dir: "logs\\captures", error_log_dir: "logs\\errors", dump_log_dir: "logs\\dumps",
      screen_trace: "no", screen_trace_dir: "logs\\screen_trace", screen_trace_max_frames: "5000", capture_mode: "render_color",
      emergency_mouse: "no", emergency_mouse_threshold: "60", emergency_hotkey: "SHIFT+ESC", emergency_flag_file: "STOP.txt", emergency_notify: "popup",
      pause_hotkey: "SHIFT+F9", pause_flag_file: "PAUSE.txt", auto_wait_ready: "yes", auto_reset_inhibit: "yes", default_timeout: "15000", settle_ms: "200", max_reset_retry: "3",
      dump_text_on_error: "yes", generate_summary_sheet: "yes", summary_position: "last", skip_if_done: "yes",
      skip_check_cols: "STATUS", skip_condition: "value", skip_done_values: "BERHASIL, OK, DONE, SUKSES", error_skip: "yes",
      auto_backup_excel: "yes", backup_dir: "data\\backups", start_row: "1", end_row: "0",
      audit_pack: "yes", audit_pack_dir: "logs\\audit_pack", audit_pack_zip: "yes", mail_profile: "", mail_pack_dir: "logs\\mail_pack", run_name: ""
    },
    tables: [],
    subs: { RESET_MENU: [{ type: "while", cond: 'not exists("Selection")', condMode: "builder", max_loop: "5", steps: [{ type: "press", key: "F3" }] }] },
    setup: [{ type: "log", msg: "Memulai tahap SETUP..." }],
    loop: [
      { type: "log", msg: "Memproses baris ke-[ROW_INDEX]..." }
    ],
    end: [{ type: "popup", msg: "Proses config RPA selesai dijalankan.", title: "RPA Selesai" }],
    on_error: []
  };
}

function getActiveEmulatorPref() {
  const raw = String(cfgObj?.headers?.emulator || "auto").trim().toLowerCase();
  return (raw === "pcomm" || raw === "acs") ? raw : "auto";
}

function getTargetSavePath(c) {
  const safe = cleanConfigName(c.name);
  if (!safe) return "";
  if (c.filePath && c.filePath.split(/[\\/]/).pop().replace(/\.txt$/i, "").toLowerCase() === safe.toLowerCase()) return c.filePath;
  return `configs\\${safe}.txt`;
}
function updateTargetPathHint() {
  const pill = document.getElementById("target-file-pill"); if (!pill || !cfgObj) return;
  const t = getTargetSavePath(cfgObj);
  pill.textContent = t ? ("Target: " + t) : "Target: (isi nama file)";
  pill.style.color = t ? "#93c5fd" : "#fbbf24";
  const actLbl = document.getElementById("run-active-mod-name");
  if (actLbl) actLbl.textContent = `${(cfgObj.name || "(Tanpa Nama)")} ${t ? "(" + t + ")" : ""}`;
}

async function syncCodePreviewNow() {
  if (!cfgObj || manualEditorDirty) return;
  normalizeAllStepsConditions(cfgObj);
  const r = await api("/api/configs/serialize", { cfg: cfgObj });
  if (r.status === "OK") {
    const ta = document.getElementById("code-preview");
    if (ta) ta.value = r.text;
    setManualDirtyState(false);
  }
}

async function onAfterStepChange(syncPreview = true, opts = {}) {
  clearTimeout(serializeDebounceTimer);
  const skipGrid = !!opts.skipGrid;
  const debounceMs = Number(opts.debounceMs || 280);
  if (syncPreview) {
    await syncCodePreviewNow();
  } else {
    markModDirty(true);
    serializeDebounceTimer = setTimeout(() => { syncCodePreviewNow(); }, debounceMs);
  }
  updateTargetPathHint();
  if (!opts.skipChips) renderChips();
  if (!skipGrid && screenLines.length) renderScreenGrid();
}
function getCurrentDesignerConfigText() {
  return document.getElementById("code-preview")?.value || "";
}

/* ==================== CONDITION BUILDER (REKURSIF + TANPA KURUNG BERLEBIH) ==================== */
function normalizeLogicalKeywords(expr) {
  let out = "", inStr = null, esc = false;
  const s = String(expr || "");
  for (let i = 0; i < s.length; i++) {
    const ch = s[i];
    if (esc) { out += ch; esc = false; continue; }
    if (ch === "\\" && inStr) { out += ch; esc = true; continue; }
    if (inStr) { out += ch; if (ch === inStr) inStr = null; continue; }
    if (ch === '"' || ch === "'") { inStr = ch; out += ch; continue; }
    const prev = i > 0 ? s[i - 1] : " ";
    if (!/[A-Za-z0-9_]/.test(prev)) {
      if (s.slice(i, i + 3) === "AND" && !/[A-Za-z0-9_]/.test(s[i + 3] || " ")) {
        out += "and"; i += 2; continue;
      }
      if (s.slice(i, i + 2) === "OR" && !/[A-Za-z0-9_]/.test(s[i + 2] || " ")) {
        out += "or"; i += 1; continue;
      }
      if (s.slice(i, i + 3) === "NOT" && !/[A-Za-z0-9_]/.test(s[i + 3] || " ")) {
        out += "not"; i += 2; continue;
      }
    }
    out += ch;
  }
  return out;
}

function unwrapOuterParens(expr) {
  let s = String(expr || "").trim();
  while (s.startsWith("(") && s.endsWith(")")) {
    let depth = 0, inStr = null, esc = false, balancedOuter = true;
    for (let i = 0; i < s.length; i++) {
      const ch = s[i];
      if (esc) { esc = false; continue; }
      if (ch === "\\" && inStr) { esc = true; continue; }
      if (inStr) { if (ch === inStr) inStr = null; continue; }
      if (ch === '"' || ch === "'") { inStr = ch; continue; }
      if (ch === "(") depth++;
      else if (ch === ")") {
        depth--;
        if (depth === 0 && i < s.length - 1) { balancedOuter = false; break; }
      }
    }
    if (balancedOuter && depth === 0) s = s.slice(1, -1).trim();
    else break;
  }
  return s;
}

function unquoteDisplayValue(raw) {
  let s = unwrapOuterParens(String(raw ?? "").trim());
  if (!s || s === '""' || s === "''" || s === '"\\"\\""' || s === '\\"\\"') return "";
  if ((s.startsWith('"') && s.endsWith('"') && s.length >= 2) ||
      (s.startsWith("'") && s.endsWith("'") && s.length >= 2)) {
    const inner = s.slice(1, -1).replace(/\\"/g, '"').replace(/\\'/g, "'");
    if (inner === '""' || inner === "''") return "";
    return inner;
  }
  return s;
}

function splitTopLevelBoolean(expr, keyword) {
  const parts = [];
  let depth = 0, inStr = null, esc = false, start = 0;
  const kwLen = keyword.length;
  for (let i = 0; i < expr.length; i++) {
    const ch = expr[i];
    if (esc) { esc = false; continue; }
    if (ch === "\\" && inStr) { esc = true; continue; }
    if (inStr) { if (ch === inStr) inStr = null; continue; }
    if (ch === '"' || ch === "'") { inStr = ch; continue; }
    if (ch === "(" || ch === "[") depth++;
    else if (ch === ")" || ch === "]") depth = Math.max(0, depth - 1);
    else if (depth === 0 && expr.slice(i, i + kwLen).toLowerCase() === keyword.toLowerCase()) {
      const prevCh = i > 0 ? expr[i - 1] : " ";
      const nextCh = i + kwLen < expr.length ? expr[i + kwLen] : " ";
      if (!/[A-Za-z0-9_]/.test(prevCh) && !/[A-Za-z0-9_]/.test(nextCh)) {
        parts.push(expr.slice(start, i).trim());
        start = i + kwLen;
        i += kwLen - 1;
      }
    }
  }
  parts.push(expr.slice(start).trim());
  return parts.length > 1 ? parts : null;
}

function splitTopLevelComparison(expr) {
  const ops = ["==", "!=", "<=", ">=", "<", ">"];
  let depth = 0, inStr = null, esc = false;
  for (let i = 0; i < expr.length; i++) {
    const ch = expr[i];
    if (esc) { esc = false; continue; }
    if (ch === "\\" && inStr) { esc = true; continue; }
    if (inStr) { if (ch === inStr) inStr = null; continue; }
    if (ch === '"' || ch === "'") { inStr = ch; continue; }
    if (ch === "(" || ch === "[") depth++;
    else if (ch === ")" || ch === "]") depth = Math.max(0, depth - 1);
    else if (depth === 0) {
      for (const op of ops) {
        if (expr.slice(i, i + op.length) === op) {
          return {
            left: expr.slice(0, i).trim(),
            op,
            right: expr.slice(i + op.length).trim()
          };
        }
      }
    }
  }
  return null;
}

function parseCondNodeRecursive(rawExpr) {
  let s = unwrapOuterParens(normalizeLogicalKeywords(rawExpr));
  if (!s) return { kind: "cond", not: false, left: "1", op: "==", right: "1" };

  const topOr = splitTopLevelBoolean(s, "or");
  if (topOr) {
    return { kind: "group", logic: "OR", not: false, items: topOr.map(parseCondNodeRecursive) };
  }
  const topAnd = splitTopLevelBoolean(s, "and");
  if (topAnd) {
    return { kind: "group", logic: "AND", not: false, items: topAnd.map(parseCondNodeRecursive) };
  }

  let isNot = false;
  const notPrefix = s.match(/^not\s+(.+)$/i);
  if (notPrefix) {
    const inner = unwrapOuterParens(notPrefix[1]);
    if (splitTopLevelBoolean(inner, "or") || splitTopLevelBoolean(inner, "and")) {
      const grp = parseCondNodeRecursive(inner);
      grp.not = !grp.not;
      return grp;
    }
    const exNot = inner.match(/^exists\((.+)\)$/i);
    if (exNot) {
      return { kind: "cond", not: true, left: "__SCREEN__", op: "exists", right: unquoteDisplayValue(exNot[1]) };
    }
    if (/^\[?[A-Za-z0-9_]+\]?$/.test(inner)) {
      return { kind: "cond", not: false, left: inner, op: "is_false", right: "" };
    }
    isNot = true;
    s = inner;
  }

  const exMatch = s.match(/^exists\((.+)\)$/i);
  if (exMatch) {
    return { kind: "cond", not: isNot, left: "__SCREEN__", op: "exists", right: unquoteDisplayValue(exMatch[1]) };
  }

  const emptyMatch = s.match(/^trim\((.+?)\)\s*(==|!=)\s*(""|'')$/);
  if (emptyMatch) {
    return { kind: "cond", not: isNot, left: unwrapOuterParens(emptyMatch[1]), op: emptyMatch[2] === "==" ? "is_empty" : "not_empty", right: "" };
  }

  const startMatch = s.match(/^str\((.+?)\)\.startswith\((.+)\)$/);
  if (startMatch) {
    return { kind: "cond", not: isNot, left: unwrapOuterParens(startMatch[1]), op: "startswith", right: unquoteDisplayValue(startMatch[2]) };
  }

  const containsMatch = s.match(/^(.+?)\s+in\s+str\((.+?)\)$/);
  if (containsMatch) {
    return { kind: "cond", not: isNot, left: unwrapOuterParens(containsMatch[2]), op: "contains", right: unquoteDisplayValue(containsMatch[1]) };
  }

  const inTblMatch = s.match(/^([A-Za-z0-9_\[\]]+)\s+(not\s+in|in)\s+(\[[A-Za-z0-9_]+\])$/i);
  if (inTblMatch) {
    const isNotIn = inTblMatch[2].toLowerCase().includes("not");
    return { kind: "cond", not: isNot, left: inTblMatch[1], op: isNotIn ? "not_in_table" : "in_table", right: inTblMatch[3] };
  }

  const cmp = splitTopLevelComparison(s);
  if (cmp) {
    return {
      kind: "cond",
      not: isNot,
      left: unwrapOuterParens(cmp.left),
      op: cmp.op,
      right: unquoteDisplayValue(cmp.right)
    };
  }

  if (/^\[?[A-Za-z0-9_]+\]?$/.test(s)) {
    return { kind: "cond", not: isNot, left: s, op: "is_true", right: "" };
  }

  return { kind: "cond", not: false, left: "", op: "raw_expr", right: isNot ? `not (${s})` : s };
}

function parseCondExprToTree(rawCond) {
  const node = parseCondNodeRecursive(rawCond);
  if (node.kind === "group" && !node.not) return node;
  return { logic: "AND", not: false, items: [node] };
}

function ensureCondTree(step) {
  if (!step.condTree || !Array.isArray(step.condTree.items) || !step.condTree.items.length) {
    step.condTree = parseCondExprToTree(step.cond);
  }
  return step.condTree;
}

function formatLiteralValue(val, op) {
  const s = String(val ?? "").trim();
  if (!s) return '""';
  if ((s.startsWith('"') && s.endsWith('"') && s.length >= 2) ||
      (s.startsWith("'") && s.endsWith("'") && s.length >= 2)) {
    return JSON.stringify(unquoteDisplayValue(s));
  }
  if (/^\[[A-Za-z0-9_]+\]$/.test(s)) return s;
  if (["<", "<=", ">", ">=", "==", "!="].includes(op) && /^-?(0|[1-9]\d*)(\.\d+)?$/.test(s)) {
    return s;
  }
  if (/^(True|False)$/i.test(s)) return s[0].toUpperCase() + s.slice(1).toLowerCase();
  return JSON.stringify(s);
}

function compileCondNode(node, isRoot = true) {
  if (!node) return "True";
  if (node.kind === "cond") {
    const op = node.op || "==";
    let expr = "True";
    if (op === "raw_expr") expr = normalizeLogicalKeywords(String(node.right || "True").trim() || "True");
    else if (op === "exists") expr = `exists(${formatLiteralValue(node.right, "exists")})`;
    else if (op === "is_true") expr = String(node.left || "True").trim() || "True";
    else if (op === "is_false") expr = `not ${String(node.left || "False").trim() || "False"}`;
    else if (op === "is_empty") expr = `trim(${String(node.left || '""').trim() || '""'}) == ""`;
    else if (op === "not_empty") expr = `trim(${String(node.left || '""').trim() || '""'}) != ""`;
    else if (op === "contains") expr = `${formatLiteralValue(node.right, "contains")} in str(${String(node.left || '""').trim() || '""'})`;
    else if (op === "startswith") expr = `str(${String(node.left || '""').trim() || '""'}).startswith(${formatLiteralValue(node.right, "startswith")})`;
    else if (op === "in_table") expr = `${String(node.left || '""').trim() || '""'} in ${node.right || "[]"}`;
    else if (op === "not_in_table") expr = `${String(node.left || '""').trim() || '""'} not in ${node.right || "[]"}`;
    else {
      const leftPart = String(node.left || '""').trim() || '""';
      const rightPart = formatLiteralValue(node.right, op);
      expr = `${leftPart} ${op} ${rightPart}`;
    }
    if (!node.not) return expr;
    if (op === "exists") return `not ${expr}`;
    return `not (${expr})`;
  }
  const childExprs = (node.items || []).map(ch => compileCondNode(ch, false)).filter(Boolean);
  if (!childExprs.length) return "True";
  const joiner = ` ${(node.logic || "AND").toLowerCase()} `;
  const joined = childExprs.join(joiner);
  if (node.not) return `not (${joined})`;
  if (!isRoot && childExprs.length > 1) return `(${joined})`;
  return joined;
}

function syncStepConditionFromTree(step) {
  if (step.condMode === "text") {
    step.cond = normalizeLogicalKeywords(step.cond);
    return;
  }
  step.cond = compileCondNode(ensureCondTree(step), true);
}

function normalizeAllStepsConditions(cfg) {
  const walk = (arr) => {
    for (const s of (arr || [])) {
      if (["if", "while", "do_while"].includes(s.type)) {
        if (s.condMode === "text") s.cond = normalizeLogicalKeywords(s.cond);
        else if (s.condTree) s.cond = compileCondNode(s.condTree, true);
        else s.cond = normalizeLogicalKeywords(s.cond);
      }
      if (s.type === "while" || s.type === "do_while") {
        const wmode = String(s.mode || "fast").toLowerCase();
        s.mode = wmode === "monitor" ? "monitor" : "fast";
        const n = parseInt(String(s.max_loop ?? "").trim(), 10);
        if (s.mode === "monitor") {
          s.max_loop = "0";
          if (!String(s.interval || "").trim()) s.interval = "10s";
          if (s.max_wait === undefined || s.max_wait === null || String(s.max_wait).trim() === "") s.max_wait = "1h";
        } else {
          s.max_loop = (!isNaN(n) && n >= 1) ? String(n) : "5";
        }
      }
      if (s.thenSteps) walk(s.thenSteps);
      if (s.elseSteps) walk(s.elseSteps);
      if (s.steps) walk(s.steps);
    }
  };
  if (!cfg) return;
  walk(cfg.setup); walk(cfg.loop); walk(cfg.end); walk(cfg.on_error);
  Object.values(cfg.subs || {}).forEach(walk);
}

function getVarChoicesForSelect() {
  const vars = new Set(BUILTIN_VARS);
  excelColsCache.forEach(c => { if (c) vars.add(c); });
  const scan = (arr) => {
    for (const s of (arr || [])) {
      if (["read", "read_near", "var", "ask"].includes(s.type) && s.var) vars.add(s.var);
      if (s.type === "lookup") (s.gets || []).forEach(g => { if (g.var || g.col) vars.add(g.var || g.col); });
      if (s.thenSteps) scan(s.thenSteps);
      if (s.elseSteps) scan(s.elseSteps);
      if (s.steps) scan(s.steps);
    }
  };
  scan(cfgObj?.setup); scan(cfgObj?.loop); scan(cfgObj?.end); scan(cfgObj?.on_error);
  Object.values(cfgObj?.subs || {}).forEach(scan);
  return Array.from(vars);
}

function renderCondBuilderDOM(step, onChangeCb) {
  const box = document.createElement("div");
  box.className = "sub-builder-box";
  const isTextMode = step.condMode === "text";
  const tree = ensureCondTree(step);
  const tableNames = (cfgObj?.tables || []).map(t => t.name).filter(Boolean);
  const varChoices = getVarChoicesForSelect();

  const head = document.createElement("div");
  head.className = "sub-builder-head";
  head.innerHTML = `<span class="sub-builder-title">CONDITION (Result: <code data-cb-preview="1">${escAttr(step.cond || "True")}</code>)</span>
    <div class="row" style="gap:4px;">
      ${!isTextMode ? '<button class="btn btn-sm" data-cb="addc">+ Condition</button><button class="btn btn-sm" data-cb="addg">+ Group ( )</button>' : ""}
      <button class="btn btn-sm" data-cb="mode">${isTextMode ? "Card Mode" : "Text Mode"}</button>
    </div>`;
  const previewCodeEl = head.querySelector('[data-cb-preview="1"]');
  const refreshLiveCondBadge = () => {
    if (previewCodeEl) previewCodeEl.textContent = step.cond || "True";
  };

  head.querySelector('[data-cb="mode"]').onclick = () => {
    step.condMode = isTextMode ? "builder" : "text";
    if (isTextMode) {
      step.cond = normalizeLogicalKeywords(step.cond);
      step.condTree = parseCondExprToTree(step.cond);
      syncStepConditionFromTree(step);
    } else {
      syncStepConditionFromTree(step);
    }
    onChangeCb(true);
  };
  if (!isTextMode) {
    head.querySelector('[data-cb="addc"]').onclick = () => {
      pushUndoSnapshot();
      tree.items.push({ kind: "cond", not: false, left: varChoices[0] ? `[${varChoices[0]}]` : "", op: "==", right: "" });
      syncStepConditionFromTree(step); onChangeCb(true);
    };
    head.querySelector('[data-cb="addg"]').onclick = () => {
      pushUndoSnapshot();
      tree.items.push({ kind: "group", logic: "AND", not: false, items: [{ kind: "cond", not: false, left: varChoices[0] ? `[${varChoices[0]}]` : "", op: "==", right: "" }] });
      syncStepConditionFromTree(step); onChangeCb(true);
    };
  }
  box.appendChild(head);

  if (isTextMode) {
    const inp = document.createElement("input");
    inp.type = "text"; inp.value = step.cond || "";
    inp.placeholder = 'Contoh: [VERR] != "" and [VSEV] < 20 atau exists("Selection")';
    inp.addEventListener("focus", () => { lastFocusedInput = inp; });
    inp.addEventListener("input", () => {
      step.cond = inp.value;
      refreshLiveCondBadge();
      onChangeCb(false);
    });
    box.appendChild(inp);
    return box;
  }

  const renderNode = (node, parentGroup, idx) => {
    const parentList = parentGroup.items;
    const groupLogic = (parentGroup.logic || "AND").toUpperCase();

    if (node.kind === "group") {
      const grp = document.createElement("div"); grp.className = "cond-group";
      const gTop = document.createElement("div"); gTop.className = "row"; gTop.style.justifyContent = "space-between";
      gTop.innerHTML = `<div class="row" style="gap:6px;">
        ${idx > 0 ? `<select data-g="join" style="width:74px;"><option ${groupLogic === "AND" ? "selected" : ""}>AND</option><option ${groupLogic === "OR" ? "selected" : ""}>OR</option></select>` : ""}
        <label class="chk"><input type="checkbox" data-g="not" ${node.not ? "checked" : ""}> NOT Group</label>
        <span style="font-size:11px;color:var(--muted);">Group ( ... )</span>
      </div>
      <div class="row" style="gap:4px;">
        <button class="btn btn-sm" data-g="add">+ Condition</button>
        <button class="btn btn-sm btn-danger" data-g="del">&#10005;</button>
      </div>`;
      if (idx > 0) gTop.querySelector('[data-g="join"]').onchange = (e) => { pushUndoSnapshot(); parentGroup.logic = e.target.value; syncStepConditionFromTree(step); onChangeCb(true); };
      gTop.querySelector('[data-g="not"]').onchange = (e) => { pushUndoSnapshot(); node.not = e.target.checked; syncStepConditionFromTree(step); onChangeCb(true); };
      gTop.querySelector('[data-g="add"]').onclick = () => { pushUndoSnapshot(); node.items.push({ kind: "cond", not: false, left: varChoices[0] ? `[${varChoices[0]}]` : "", op: "==", right: "" }); syncStepConditionFromTree(step); onChangeCb(true); };
      gTop.querySelector('[data-g="del"]').onclick = () => { pushUndoSnapshot(); parentList.splice(idx, 1); syncStepConditionFromTree(step); onChangeCb(true); };
      grp.appendChild(gTop);
      (node.items || []).forEach((ch, cIdx) => grp.appendChild(renderNode(ch, node, cIdx)));
      return grp;
    }

    const row = document.createElement("div"); row.className = "cond-row";
    const op = node.op || "==";
    const noRight = ["is_true", "is_false", "is_empty", "not_empty", "raw_expr"].includes(op);
    const isTableOp = ["in_table", "not_in_table"].includes(op);
    const isScreenOp = op === "exists";

    let leftHtml = "";
    if (!isScreenOp && op !== "raw_expr") {
      leftHtml = `<input type="text" data-c="left" style="width:145px;" value="${escAttr(node.left)}" placeholder="[VAR] atau nilai">`;
    }
    let rightHtml = "";
    if (op === "raw_expr") {
      rightHtml = `<input type="text" data-c="right" style="flex:1;min-width:180px;" value="${escAttr(node.right)}" placeholder="Rumus bebas, misal: len([NO_REK]) == 10">`;
    } else if (!noRight) {
      if (isTableOp) {
        rightHtml = `<select data-c="right" style="width:140px;">${tableNames.map(t => `<option value="[${escAttr(t)}]" ${node.right === `[${t}]` ? "selected" : ""}>[${escAttr(t)}]</option>`).join("")}</select>`;
      } else {
        const ph = op === "exists" ? "Teks di layar, misal: Selection" : (["<", "<=", ">", ">="].includes(op) ? "Angka/Var, misal: 20" : "Teks / Angka / kosong=blank");
        rightHtml = `<input type="text" data-c="right" style="width:165px;" value="${escAttr(node.right)}" placeholder="${escAttr(ph)}">`;
      }
    }

    row.innerHTML = `
      ${idx > 0 ? `<select data-c="join" style="width:66px;" title="Gabung syarat: AND = semua harus benar | OR = cukup salah satu benar"><option ${groupLogic === "AND" ? "selected" : ""}>AND</option><option ${groupLogic === "OR" ? "selected" : ""}>OR</option></select>` : ""}
      <label class="chk" title="Balikkan hasil syarat (True jadi False / sebaliknya)"><input type="checkbox" data-c="not" ${node.not ? "checked" : ""}> NOT</label>
      ${leftHtml}
      <select data-c="op" style="width:112px;" title="Operator syarat: == (sama) | != (tidak sama) | &lt; &lt;= &gt; &gt;= (perbandingan angka) | Screen Has (cek teks di layar 5250) | True/False (cek flag) | Contains/Starts (cek teks) | Empty/Not Empty (kosong/terisi) | In Table (cek [TABLE]) | Formula (rumus bebas)">
        <option value="==" ${op === "==" ? "selected" : ""}>==</option>
        <option value="!=" ${op === "!=" ? "selected" : ""}>!=</option>
        <option value="<" ${op === "<" ? "selected" : ""}>&lt;</option>
        <option value="<=" ${op === "<=" ? "selected" : ""}>&le;</option>
        <option value=">" ${op === ">" ? "selected" : ""}>&gt;</option>
        <option value=">=" ${op === ">=" ? "selected" : ""}>&ge;</option>
        <option value="exists" ${op === "exists" ? "selected" : ""}>Screen Has</option>
        <option value="is_true" ${op === "is_true" ? "selected" : ""}>True</option>
        <option value="is_false" ${op === "is_false" ? "selected" : ""}>False</option>
        <option value="contains" ${op === "contains" ? "selected" : ""}>Contains</option>
        <option value="startswith" ${op === "startswith" ? "selected" : ""}>Starts</option>
        <option value="is_empty" ${op === "is_empty" ? "selected" : ""}>Empty</option>
        <option value="not_empty" ${op === "not_empty" ? "selected" : ""}>Not Empty</option>
        <option value="in_table" ${op === "in_table" ? "selected" : ""}>In Table</option>
        <option value="not_in_table" ${op === "not_in_table" ? "selected" : ""}>Not In Table</option>
        <option value="raw_expr" ${op === "raw_expr" ? "selected" : ""}>Formula</option>
      </select>
      ${rightHtml}
      <button class="btn btn-sm btn-danger" data-c="del" style="margin-left:auto;" title="Hapus syarat ini">&#10005;</button>`;

    if (idx > 0) row.querySelector('[data-c="join"]').onchange = (e) => { pushUndoSnapshot(); parentGroup.logic = e.target.value; syncStepConditionFromTree(step); onChangeCb(true); };
    row.querySelector('[data-c="not"]').onchange = (e) => { pushUndoSnapshot(); node.not = e.target.checked; syncStepConditionFromTree(step); onChangeCb(true); };
    row.querySelector('[data-c="op"]').onchange = (e) => {
      pushUndoSnapshot(); node.op = e.target.value;
      if (["in_table", "not_in_table"].includes(node.op) && tableNames.length && !node.right) node.right = `[${tableNames[0]}]`;
      syncStepConditionFromTree(step); onChangeCb(true);
    };
    row.querySelectorAll('input[type="text"]').forEach(inp => {
      inp.addEventListener("focus", () => { lastFocusedInput = inp; });
      inp.addEventListener("input", () => {
        node[inp.dataset.c] = inp.value;
        syncStepConditionFromTree(step);
        refreshLiveCondBadge();
        onChangeCb(false);
      });
    });
    const rSel = row.querySelector('select[data-c="right"]');
    if (rSel) rSel.onchange = (e) => { pushUndoSnapshot(); node.right = e.target.value; syncStepConditionFromTree(step); onChangeCb(true); };
    row.querySelector('[data-c="del"]').onclick = () => { pushUndoSnapshot(); parentList.splice(idx, 1); syncStepConditionFromTree(step); onChangeCb(true); };
    return row;
  };

  (tree.items || []).forEach((item, idx) => box.appendChild(renderNode(item, tree, idx)));
  return box;
}

/* ==================== LOOKUP BUILDER ==================== */
function renderLookupBuilderDOM(step, onChangeCb) {
  const box = document.createElement("div");
  box.className = "sub-builder-box";
  step.matches = step.matches || [{ col: "", val: "" }];
  step.gets = step.gets || [{ col: "", var: "", defval: "" }];
  const tables = cfgObj?.tables || [];
  const tblObj = tables.find(t => t.name === step.table);
  const cols = (tblObj?.cols || []).map(c => c.name).filter(Boolean);

  const top = document.createElement("div");
  top.className = "row"; top.style.marginBottom = "8px";
  top.innerHTML = `<div style="flex:1;"><label>Reference Table ([TABLE])</label>
    <select data-l="table">${tables.length ? tables.map(t => `<option value="${escAttr(t.name)}" ${t.name === step.table ? "selected" : ""}>[${escAttr(t.name)}] (${escAttr(t.format)})</option>`).join("") : '<option value="">(Create one in Reference Tables)</option>'}</select></div>`;
  const tSel = top.querySelector('[data-l="table"]');
  if (!step.table && tables.length) { step.table = tables[0].name; }
  tSel.onchange = (e) => { pushUndoSnapshot(); step.table = e.target.value; onChangeCb(true); };
  box.appendChild(top);

  const mBox = document.createElement("div"); mBox.className = "sub-builder-head";
  mBox.innerHTML = `<span class="sub-builder-title">MATCH CRITERIA</span><button class="btn btn-sm" data-l="addm">+ Match</button>`;
  mBox.querySelector('[data-l="addm"]').onclick = () => { pushUndoSnapshot(); step.matches.push({ col: cols[0] || "", val: "" }); onChangeCb(true); };
  box.appendChild(mBox);

  step.matches.forEach((m, mi) => {
    const r = document.createElement("div"); r.className = "cond-row";
    r.innerHTML = `<select data-m="col" style="width:150px;">${cols.length ? cols.map(c => `<option ${c === m.col ? "selected" : ""}>${escAttr(c)}</option>`).join("") : `<option value="${escAttr(m.col)}">${escAttr(m.col || "Kolom")}</option>`}</select>
      <span>=</span>
      <input type="text" data-m="val" style="flex:1;" value="${escAttr(m.val)}" placeholder="Nilai / [VAR], misal: [VKSM]">
      <button class="btn btn-sm btn-danger" data-m="del">&#10005;</button>`;
    if (!m.col && cols.length) m.col = cols[0];
    r.querySelector('[data-m="col"]').onchange = (e) => { pushUndoSnapshot(); m.col = e.target.value; onChangeCb(true); };
    const vInp = r.querySelector('[data-m="val"]');
    vInp.addEventListener("focus", () => { lastFocusedInput = vInp; });
    vInp.addEventListener("input", () => { m.val = vInp.value; onChangeCb(false); });
    r.querySelector('[data-m="del"]').onclick = () => { pushUndoSnapshot(); step.matches.splice(mi, 1); onChangeCb(true); };
    box.appendChild(r);
  });

  const gBox = document.createElement("div"); gBox.className = "sub-builder-head mt-8";
  gBox.innerHTML = `<span class="sub-builder-title">EXTRACT COLUMNS (GET)</span><button class="btn btn-sm" data-l="addg">+ Get Column</button>`;
  gBox.querySelector('[data-l="addg"]').onclick = () => { pushUndoSnapshot(); step.gets.push({ col: cols[1] || cols[0] || "", var: "", defval: "" }); onChangeCb(true); };
  box.appendChild(gBox);

  step.gets.forEach((g, gi) => {
    const r = document.createElement("div"); r.className = "cond-row";
    r.innerHTML = `<select data-g="col" style="width:135px;">${cols.length ? cols.map(c => `<option ${c === g.col ? "selected" : ""}>${escAttr(c)}</option>`).join("") : `<option value="${escAttr(g.col)}">${escAttr(g.col || "Kolom")}</option>`}</select>
      <span>-&gt;</span>
      <input type="text" data-g="var" style="width:125px;" value="${escAttr(g.var)}" placeholder="Var (mis: VSEV)">
      <input type="text" data-g="defval" style="flex:1;" value="${escAttr(g.defval)}" placeholder="Default jika kosong (mis: 0)">
      <button class="btn btn-sm btn-danger" data-g="del">&#10005;</button>`;
    if (!g.col && cols.length) g.col = cols[0];
    r.querySelector('[data-g="col"]').onchange = (e) => { pushUndoSnapshot(); g.col = e.target.value; onChangeCb(true); };
    r.querySelectorAll('input[type="text"]').forEach(inp => {
      inp.addEventListener("focus", () => { lastFocusedInput = inp; });
      inp.addEventListener("input", () => { g[inp.dataset.g] = inp.value; onChangeCb(false); });
    });
    r.querySelector('[data-g="del"]').onclick = () => { pushUndoSnapshot(); step.gets.splice(gi, 1); onChangeCb(true); };
    box.appendChild(r);
  });

  return box;
}

/* ==================== TABEL REFERENSI ([TABLE]) & RULER ==================== */
let rulerLines = [], rulerDragStart = null, rulerDragEnd = null, rulerDragging = false, rulerTargetTableIdx = 0;

function addTableSpec() {
  pushUndoSnapshot();
  cfgObj.tables = cfgObj.tables || [];
  cfgObj.tables.push({
    name: `TABEL_${cfgObj.tables.length + 1}`,
    file: "rules\\data_tabel.txt",
    format: "fixed",
    skip_lines: "0",
    sep: ",",
    sheet: "",
    has_header: "yes",
    case_sensitive: "no",
    cols: [{ name: "KODE", start: "1", len: "7", type: "str" }]
  });
  renderEditor(); onAfterStepChange();
}

function renderTablesSection() {
  const area = document.getElementById("editor-area");
  const tables = cfgObj.tables || [];
  if (!tables.length) {
    area.innerHTML = '<div class="card" style="text-align:center;color:var(--muted);padding:26px;">Belum ada Tabel Referensi. Klik <b>+ Tambah Tabel Referensi</b> untuk mendefinisikan data lookup atau daftar (fixed-width, CSV, Excel, atau teks polos).</div>';
    return;
  }
  area.innerHTML = tables.map((t, ti) => {
    const fmt = t.format || "fixed";
    const isFixed = fmt === "fixed";
    const isDelim = fmt === "delimited";
    const isExcel = fmt === "excel";
    return `<div class="table-card">
      <div class="row" style="justify-content:space-between;margin-bottom:8px;">
        <div class="row" style="flex:1;">
          <b style="color:var(--cyan);">[TABLE:</b>
          <input type="text" style="width:160px;font-family:Consolas,monospace;" value="${escAttr(t.name)}" placeholder="Nama Tabel, mis: KSM" oninput="pushUndoSnapshot();cfgObj.tables[${ti}].name=this.value.trim().toUpperCase();onAfterStepChange(false)">
          <b>]</b>
        </div>
        <button class="btn btn-sm btn-danger" onclick="pushUndoSnapshot();cfgObj.tables.splice(${ti},1);renderEditor();onAfterStepChange()">Delete Table</button>
      </div>
      <div class="grid-3">
        <div><label title="Format file tabel: Fixed-Width = kolom posisi tetap | CSV = dipisah tanda koma/titik koma | Excel = sheet .xlsx | Plain List = 1 baris 1 nilai">File Format</label>
          <select onchange="pushUndoSnapshot();cfgObj.tables[${ti}].format=this.value;renderEditor();onAfterStepChange()" title="Fixed-Width (posisi awal + panjang) | CSV (pemisah , / ; / |) | Excel (.xlsx) | Plain List (1 baris = 1 nilai)">
            <option value="fixed" ${fmt === "fixed" ? "selected" : ""}>Fixed-Width</option>
            <option value="delimited" ${fmt === "delimited" ? "selected" : ""}>CSV</option>
            <option value="excel" ${fmt === "excel" ? "selected" : ""}>Excel</option>
            <option value="plain" ${fmt === "plain" ? "selected" : ""}>Plain List</option>
          </select>
        </div>
        <div><label>Skip Top Lines</label><input type="number" min="0" value="${escAttr(t.skip_lines ?? 0)}" placeholder="0" oninput="cfgObj.tables[${ti}].skip_lines=this.value;onAfterStepChange(false)"></div>
        <div><label title="Bedakan huruf besar & kecil saat pencocokan lookup">Case Sensitive</label><select onchange="pushUndoSnapshot();cfgObj.tables[${ti}].case_sensitive=this.value;onAfterStepChange()" title="No = abaikan huruf besar/kecil | Yes = harus sama persis"><option value="no" ${t.case_sensitive !== "yes" ? "selected" : ""}>No</option><option value="yes" ${t.case_sensitive === "yes" ? "selected" : ""}>Yes</option></select></div>
      </div>
      <div class="mt-8">
        <label>Table File Path</label>
        <div class="row">
          <input type="text" value="${escAttr(t.file)}" placeholder="e.g. rules\\ksm.txt" oninput="cfgObj.tables[${ti}].file=this.value;onAfterStepChange(false)">
          <button class="btn btn-sm" onclick="browseTableFile(${ti})">Browse</button>
          <button class="btn btn-sm btn-blue" onclick="openTableRuler(${ti})">Inspect File</button>
        </div>
      </div>
      ${isDelim ? `<div class="grid-2 mt-8">
        <div><label>Delimiter</label><input type="text" value="${escAttr(t.sep ?? ",")}" placeholder=", or ; or | or TAB" oninput="cfgObj.tables[${ti}].sep=this.value;onAfterStepChange(false)"></div>
        <div><label title="Baris pertama file CSV berisi nama kolom header">Has Header Row</label><select onchange="pushUndoSnapshot();cfgObj.tables[${ti}].has_header=this.value;onAfterStepChange()" title="Yes = baris pertama adalah header | No = baris pertama langsung data"><option value="yes" ${t.has_header !== "no" ? "selected" : ""}>Yes</option><option value="no" ${t.has_header === "no" ? "selected" : ""}>No</option></select></div>
      </div>` : ""}
      ${isExcel ? `<div class="mt-8"><label>Excel Sheet Name (empty = first sheet)</label><input type="text" value="${escAttr(t.sheet || "")}" placeholder="e.g. KSM" oninput="cfgObj.tables[${ti}].sheet=this.value;onAfterStepChange(false)"></div>` : ""}
      ${fmt !== "plain" ? `<div class="sub-builder-box mt-8">
        <div class="sub-builder-head">
          <span class="sub-builder-title">COLUMN DEFINITIONS (${isFixed ? "1-Based Start & Length" : "Column Data Types"})</span>
          <button class="btn btn-sm" onclick="pushUndoSnapshot();cfgObj.tables[${ti}].cols.push({name:'COL',start:'1',len:'10',type:'str'});renderEditor();onAfterStepChange()">+ Add Column</button>
        </div>
        ${(t.cols || []).map((c, ci) => `<div class="cond-row">
          <input type="text" style="width:130px;" value="${escAttr(c.name)}" placeholder="Column Name" oninput="cfgObj.tables[${ti}].cols[${ci}].name=this.value.trim().toUpperCase();onAfterStepChange(false)">
          ${isFixed ? `<label style="margin:0;">Start:</label><input type="number" min="1" style="width:72px;" value="${escAttr(c.start ?? 1)}" oninput="cfgObj.tables[${ti}].cols[${ci}].start=this.value;onAfterStepChange(false)">
          <label style="margin:0;">Length:</label><input type="number" min="1" style="width:72px;" value="${escAttr(c.len ?? 10)}" oninput="cfgObj.tables[${ti}].cols[${ci}].len=this.value;onAfterStepChange(false)">` : ""}
          ${isDelim ? `<label style="margin:0;">Col #:</label><input type="number" min="1" style="width:70px;" value="${escAttr(c.start ?? (ci + 1))}" oninput="cfgObj.tables[${ti}].cols[${ci}].start=this.value;onAfterStepChange(false)">` : ""}
          <select style="width:86px;" onchange="pushUndoSnapshot();cfgObj.tables[${ti}].cols[${ci}].type=this.value;onAfterStepChange()" title="Tipe data kolom: Text (str), Int (bilangan bulat), Float (desimal)">
            <option value="str" ${c.type === "str" ? "selected" : ""}>Text</option>
            <option value="int" ${c.type === "int" ? "selected" : ""}>Int</option>
            <option value="float" ${c.type === "float" ? "selected" : ""}>Float</option>
          </select>
          <button class="btn btn-sm btn-danger" style="margin-left:auto;" onclick="pushUndoSnapshot();cfgObj.tables[${ti}].cols.splice(${ci},1);renderEditor();onAfterStepChange()">&#10005;</button>
        </div>`).join("")}
      </div>` : `<div class="step-hint">Daftar polos: setiap baris non-kosong diperlakukan sebagai 1 nilai untuk dicek dengan operator <b>Ada di Tabel</b> / <b>Tidak di Tabel</b>.</div>`}
    </div>`;
  }).join("");
}

async function browseTableFile(ti) {
  const r = await api("/api/browse", { type: "table", title: "Pilih File Tabel Referensi", initial_dir: cfgObj.tables[ti].file });
  if (r.path) { pushUndoSnapshot(); cfgObj.tables[ti].file = r.path; renderEditor(); onAfterStepChange(); }
}

async function openTableRuler(ti) {
  rulerTargetTableIdx = ti;
  const fp = cfgObj.tables[ti]?.file || "";
  if (!fp) { toast("Isi atau Browse file tabel terlebih dahulu.", true); return; }
  const r = await api("/api/table/ruler", { path: fp, max_lines: 16 });
  if (r.status !== "OK") { toast("GAGAL BACA FILE: " + r.msg, true); return; }
  rulerDragStart = null; rulerDragEnd = null;
  document.getElementById("ruler-pick-info").textContent = "Belum ada blok";
  document.getElementById("ruler-pick-sample").textContent = "-";
  document.getElementById("ruler-col-name").value = "";
  const grid = document.getElementById("ruler-grid");
  grid.innerHTML = "";

  if (r.kind === "excel") {
    const sh = r.sheets?.[0] || "";
    const rows = r.preview?.[sh] || [];
    grid.innerHTML = `<div style="margin-bottom:6px;color:#34d399;">Sheet: <b>${escAttr(sh)}</b> (menampilkan ${rows.length} baris pertama)</div>` +
      rows.map((cells, ri) => `<div style="padding:2px 4px;border-bottom:1px solid #1e293b;"><b>${ri + 1}:</b> ${escAttr(cells.join("  |  "))}</div>`).join("");
    openModal("ruler-modal");
    return;
  }

  const maxLen = Math.min(120, Math.max(80, r.max_len || 80));
  rulerLines = (r.lines || []).map(l => l.padEnd(maxLen, " ").slice(0, maxLen));
  let hdr = `<div style="display:flex;color:#94a3b8;border-bottom:1px solid #334155;padding-bottom:3px;margin-bottom:4px;"><span style="min-width:26px;">Ln</span>`;
  for (let c = 1; c <= maxLen; c++) {
    const mark = c % 10 === 0 ? String(c).slice(-2) : (c % 5 === 0 ? "+" : ".");
    hdr += `<span style="display:inline-block;width:7.2px;text-align:center;font-size:9.5px;">${mark}</span>`;
  }
  hdr += `</div>`;
  grid.insertAdjacentHTML("beforeend", hdr);

  rulerLines.forEach((line, rIdx) => {
    const rowDiv = document.createElement("div"); rowDiv.style.whiteSpace = "pre"; rowDiv.style.display = "flex";
    const rn = document.createElement("span"); rn.style.color = "#64748b"; rn.style.minWidth = "26px"; rn.textContent = String(rIdx + 1).padStart(2, "0");
    rowDiv.appendChild(rn);
    for (let cIdx = 0; cIdx < line.length; cIdx++) {
      const sp = document.createElement("span");
      sp.className = "r-cell"; sp.dataset.r = rIdx + 1; sp.dataset.c = cIdx + 1;
      sp.style.display = "inline-block"; sp.style.width = "7.2px"; sp.style.textAlign = "center"; sp.style.cursor = "crosshair";
      sp.textContent = line[cIdx];
      sp.onmousedown = () => { rulerDragging = true; rulerDragStart = { r: rIdx + 1, c: cIdx + 1 }; rulerDragEnd = { ...rulerDragStart }; paintRulerSel(); };
      sp.onmouseover = () => { if (rulerDragging && rulerDragStart?.r === rIdx + 1) { rulerDragEnd = { r: rIdx + 1, c: cIdx + 1 }; paintRulerSel(); } };
      rowDiv.appendChild(sp);
    }
    grid.appendChild(rowDiv);
  });
  openModal("ruler-modal");
}

function getRulerSel() {
  if (!rulerDragStart || !rulerDragEnd || !rulerLines.length) return null;
  const r = rulerDragStart.r, c1 = Math.min(rulerDragStart.c, rulerDragEnd.c), c2 = Math.max(rulerDragStart.c, rulerDragEnd.c);
  return { start: c1, len: c2 - c1 + 1, sample: (rulerLines[r - 1] || "").slice(c1 - 1, c2).trim() };
}
function paintRulerSel() {
  const info = getRulerSel();
  document.querySelectorAll(".r-cell").forEach(el => { el.style.background = ""; el.style.color = "#7dd3fc"; });
  if (!info) return;
  const c2 = info.start + info.len - 1;
  document.querySelectorAll(".r-cell").forEach(el => {
    const c = Number(el.dataset.c);
    if (c >= info.start && c <= c2) { el.style.background = "#10b981"; el.style.color = "#000"; }
  });
  document.getElementById("ruler-pick-info").textContent = `Awal: ${info.start} | Panjang: ${info.len}`;
  document.getElementById("ruler-pick-sample").textContent = info.sample || "(kosong)";
}
function applyRulerSelectionToTable() {
  const info = getRulerSel();
  if (!info) { toast("Drag (seret) pada baris teks di penggaris dulu.", true); return; }
  const nm = (document.getElementById("ruler-col-name").value || "").trim().toUpperCase() || `KOL_${info.start}`;
  const tp = document.getElementById("ruler-col-type").value || "str";
  pushUndoSnapshot();
  const tbl = cfgObj.tables[rulerTargetTableIdx];
  tbl.format = "fixed";
  tbl.cols = tbl.cols || [];
  tbl.cols.push({ name: nm, start: String(info.start), len: String(info.len), type: tp });
  closeModal("ruler-modal");
  renderEditor(); onAfterStepChange();
  toast(`Kolom ${nm} (Awal ${info.start}, Panjang ${info.len}) ditambahkan ke [${tbl.name}].`);
}

/* ==================== DRAG-AND-DROP ENGINE + AUTO-SCROLL LOOP ==================== */
function clearDropHighlightsOnly() {
  document.querySelectorAll(".drop-top, .drop-bot, .drop-zone-over").forEach(el => {
    el.classList.remove("drop-top", "drop-bot", "drop-zone-over");
  });
}

function stopDragAutoScroll() {
  if (dragAutoScrollRaf) {
    cancelAnimationFrame(dragAutoScrollRaf);
    dragAutoScrollRaf = null;
  }
  lastDragClientY = null;
}

function startDragAutoScrollLoop() {
  if (dragAutoScrollRaf) return;
  const tick = () => {
    if (!draggedRef) {
      dragAutoScrollRaf = null;
      return;
    }
    const scroller = document.querySelector(".canvas-col");
    if (scroller && lastDragClientY !== null) {
      const rect = scroller.getBoundingClientRect();
      const edgeZone = 78;
      if (lastDragClientY > rect.bottom - edgeZone) {
        const intensity = Math.min(26, Math.max(8, Math.round((lastDragClientY - (rect.bottom - edgeZone)) / 3)));
        scroller.scrollTop += intensity;
      } else if (lastDragClientY < rect.top + edgeZone) {
        const intensity = Math.min(26, Math.max(8, Math.round(((rect.top + edgeZone) - lastDragClientY) / 3)));
        scroller.scrollTop -= intensity;
      }
    }
    dragAutoScrollRaf = requestAnimationFrame(tick);
  };
  dragAutoScrollRaf = requestAnimationFrame(tick);
}

function clearAllDragVisuals() {
  draggedRef = null;
  stopDragAutoScroll();
  document.querySelectorAll(".is-dragging, .drop-top, .drop-bot, .drop-zone-over").forEach(el => {
    el.classList.remove("is-dragging", "drop-top", "drop-bot", "drop-zone-over");
  });
  document.querySelectorAll(".step-card").forEach(el => {
    el.draggable = false;
  });
}

document.addEventListener("dragover", (e) => {
  if (!draggedRef) return;
  lastDragClientY = e.clientY;
}, { capture: true });

document.addEventListener("drop", () => {
  if (draggedRef) clearAllDragVisuals();
});
document.addEventListener("dragend", () => {
  if (draggedRef) clearAllDragVisuals();
});
window.addEventListener("mouseup", () => {
  const wasMarkDrag = isDragging && recMarkPickActive && dragStart && dragEnd;
  isDragging = false;
  rulerDragging = false;
  sfDragging = false;
  if (wasMarkDrag) {
    completeRecMarkAreaDrag();
  }
  if (!draggedRef) {
    document.querySelectorAll(".step-card").forEach(el => { el.draggable = false; });
  }
});

/* ==================== DESIGNER RENDER + NESTED DRAG & DROP ==================== */

/* ==================== SMART SUB-FILL SLOTS & AUTO-GUARD ENGINE ==================== */
const CMD_TITLES = {
  fill: "Fill Field",
  fill_row: "Fill Row",
  fill_at: "Fill Pos",
  read_near: "Read Field",
  focus: "Focus Field",
  cursor_at: "Move Cursor",
  cursor_text: "Find Cursor",
  press: "Press Key",
  type: "Type Text",
  type_at: "Type Pos",
  read: "Read Area",
  read_subfile: "Read Subfile",
  wait_text: "Wait Text",
  wait_ready: "Wait Ready",
  sleep: "Sleep",
  if: "IF Condition",
  while: "WHILE Loop",
  do_while: "DO-WHILE",
  lookup: "Lookup",
  var: "Set Var",
  call: "Call Subflow",
  use_auth: "Use Login",
  save: "Save Col",
  save_img: "Save Image",
  mark: "Red Mark",
  snap: "Screenshot",
  snap_err: "Error Snap",
  dump: "Dump Text",
  zip_files: "ZIP Files",
  send_email: "Send Email",
  log: "Write Log",
  pause: "Pause",
  popup: "Popup",
  ask: "Ask User",
  continue: "Continue",
  break: "Break",
  stop: "Stop",
  close_session: "Close PC5250",
  raw: "Raw DSL"
};
const INSPECTABLE_TYPES = new Set(["fill", "fill_row", "read_near", "focus", "cursor_text"]);

function renderOccPickerHTML(obj, compact = false) {
  const occRaw = String(obj?.occurrence || "1").trim().toLowerCase();
  const occMode = (occRaw === "1" || occRaw === "") ? "1" : (occRaw === "last" ? "last" : "custom");
  const tip = "Urutan kemunculan teks jika muncul lebih dari 1 kali di layar: 1st = pertama | Last = terakhir | Custom # = urutan ke-N";
  const selW = compact ? ' style="width:76px;flex:none;"' : ' style="flex:1;"';
  return `<div class="row" style="gap:4px;" title="${escAttr(tip)}">`
    + `<select data-occ-sel="1"${selW} title="${escAttr(tip)}">`
    + `<option value="1" ${occMode === "1" ? "selected" : ""}>1st</option>`
    + `<option value="last" ${occMode === "last" ? "selected" : ""}>Last</option>`
    + `<option value="custom" ${occMode === "custom" ? "selected" : ""}>Custom #</option>`
    + `</select>`
    + (occMode === "custom" ? `<input type="number" min="1" data-k="occurrence" style="width:54px;" value="${escAttr(obj.occurrence || "2")}" placeholder="2" title="Nomor urut kemunculan teks ke-N">` : "")
    + `</div>`;
}

function getFillClearMode(obj) {
  if (!obj) return "erase";
  if (String(obj.erase || "yes").toLowerCase() === "no") return "keep";
  if (String(obj.field_exit || "no").toLowerCase() === "yes") return "fldext";
  return "erase";
}
function applyFillClearMode(obj, mode) {
  if (!obj) return;
  if (mode === "keep") {
    obj.erase = "no";
    obj.field_exit = "no";
  } else if (mode === "fldext") {
    obj.erase = "yes";
    obj.field_exit = "yes";
  } else {
    obj.erase = "yes";
    obj.field_exit = "no";
  }
}
function renderFillClearSelectHTML(obj, attrStr = 'data-fill-mode="1"', compact = false) {
  const m = getFillClearMode(obj);
  const st = compact ? ' style="width:124px;flex:none;font-size:11px;padding:3px 6px;"' : '';
  const tip = "Clear & Type (EraseEOF): hapus isi lama ke kanan lalu ketik (contoh 'ABCDEFG' + '1' -> '1      ') | Clear + FldExit (NUM/FER): hapus kanan + ketik + tekan Field Exit (wajib untuk field angka agar rata kanan) | Overwrite (Keep Right): timpa huruf depan saja, karakter kanan TETAP UTUH (contoh 'ABCDEFG' + '1' -> '1BCDEFG')";
  return `<select ${attrStr}${st} title="${escAttr(tip)}">`
    + `<option value="erase" ${m === "erase" ? "selected" : ""}>Clear &amp; Type</option>`
    + `<option value="fldext" ${m === "fldext" ? "selected" : ""}>Clear + FldExit</option>`
    + `<option value="keep" ${m === "keep" ? "selected" : ""}>Overwrite</option>`
    + `</select>`;
}

function renderSubFillSlotsDOM(step, onChangeCb) {
  step.slots = step.slots || [];
  const box = document.createElement("div");
  box.className = "sub-builder-box";
  const head = document.createElement("div");
  head.className = "sub-builder-head";
  head.innerHTML = `<span class="sub-builder-title" title="Daftar kotak input 5250 yang terdeteksi di sebelah label ini">INPUT SLOTS (${step.slots.length})</span>
    <button class="btn btn-sm" data-sf="add" title="Tambah slot input manual pada label yang sama">+ Add Slot</button>`;
  head.querySelector('[data-sf="add"]').onclick = () => {
    pushUndoSnapshot();
    step.slots.push({ slot: String(step.slots.length + 1), dir: "right", line: "1", spec: "ALPHA(10)", value: "", field_exit: "no", erase: "yes", disabled: false });
    onChangeCb(true);
  };
  box.appendChild(head);

  step.slots.forEach((sl, si) => {
    const row = document.createElement("div");
    const dStr = String(sl.dir || "right").toLowerCase();
    const sStr = String(sl.slot || (si + 1));
    const lStr = String(sl.line || "1");
    const tagLbl = (dStr === "right" ? "Right" : (dStr === "left" ? "Left" : "Below")) + " #" + sStr + (lStr !== "1" ? ` L${lStr}` : "");
    row.className = "subfill-slot-row" + (sl.disabled ? " is-off" : "");
    row.dataset.slotKey = `${dStr}#${sStr}#${lStr}`;
    row.innerHTML = `
      <span class="slot-badge" title="Posisi relatif kotak input terhadap label">${escAttr(tagLbl)}</span>
      ${sl.spec ? `<span class="slot-badge" style="color:#fde68a;" title="Validasi tipe & panjang field otomatis">${escAttr(sl.spec)}</span>` : ""}
      ${sl.screen_val ? `<span class="slot-badge" style="color:#94a3b8;" title="Isi saat ini di layar PC5250">Screen: "${escAttr(sl.screen_val)}"</span>` : ""}
      <input type="text" data-sf="val" style="flex:1;min-width:120px;" value="${escAttr(sl.value || "")}" placeholder="Value / [COL] (empty = skip)" title="Nilai teks atau variabel [KOLOM_EXCEL] untuk slot ini (kosongkan untuk melewati)">
      ${renderFillClearSelectHTML(sl, 'data-sf="mode"', true)}
      <button class="btn btn-sm" data-sf="tog" title="${sl.disabled ? "Aktifkan kembali slot ini" : "Nonaktifkan sementara slot ini"}">${sl.disabled ? "Enable" : "&#10005;"}</button>`;

    row.onmouseenter = () => { hoveredSlotKey = row.dataset.slotKey; highlightHoveredFieldOnScreen(); };
    row.onmouseleave = () => { hoveredSlotKey = ""; highlightHoveredFieldOnScreen(); };

    const vInp = row.querySelector('[data-sf="val"]');
    vInp.addEventListener("focus", () => { lastFocusedInput = vInp; });
    vInp.addEventListener("input", () => { sl.value = vInp.value; onChangeCb(false); });
    row.querySelector('[data-sf="mode"]').onchange = (e) => { pushUndoSnapshot(); applyFillClearMode(sl, e.target.value); onChangeCb(true); };
    row.querySelector('[data-sf="tog"]').onclick = () => { pushUndoSnapshot(); sl.disabled = !sl.disabled; onChangeCb(true); };
    box.appendChild(row);
  });

  return box;
}

function formatFillDataForGuard(stepObj) {
  if (Array.isArray(stepObj.slots) && stepObj.slots.length > 0) {
    const activeSlots = stepObj.slots.filter(sl => !sl.disabled);
    const filled = activeSlots
      .map((sl, i) => {
        const v = String(sl.value ?? "").trim();
        return v ? `Slot#${sl.slot || (i + 1)}=${v}` : "";
      })
      .filter(Boolean);
    if (filled.length) return filled.join(", ");
    return "(data slot belum diisi)";
  }
  const v = String(stepObj.value ?? "").trim();
  return v || "(kosong)";
}

function getAutoGuardSpec(stepObj) {
  const t = stepObj.type || "";
  if (t === "fill") {
    const lbl = stepObj.label || "(tanpa label)";
    const dataInfo = formatFillDataForGuard(stepObj);
    return {
      cond: "[FILL_OK] == False",
      condTree: { logic: "AND", not: false, items: [{ kind: "cond", not: false, left: "[FILL_OK]", op: "==", right: "False" }] },
      msg: `[ROW_INDEX] Field '${lbl}' tidak ditemukan / gagal diisi | Data: ${dataInfo} | Alasan: [FILL_REASON]`
    };
  }
  if (t === "fill_row") {
    const m = stepObj.match || "(tanpa teks)";
    const v = String(stepObj.value ?? "").trim() || "(kosong)";
    return {
      cond: "[FILL_OK] == False",
      condTree: { logic: "AND", not: false, items: [{ kind: "cond", not: false, left: "[FILL_OK]", op: "==", right: "False" }] },
      msg: `[ROW_INDEX] Baris '${m}' atau field isian pada baris tersebut tidak ditemukan | Data: ${v} | Alasan: [FILL_REASON]`
    };
  }
  if (t === "fill_at") {
    const v = String(stepObj.value ?? "").trim() || "(kosong)";
    return {
      cond: "[FILL_OK] == False",
      condTree: { logic: "AND", not: false, items: [{ kind: "cond", not: false, left: "[FILL_OK]", op: "==", right: "False" }] },
      msg: `[ROW_INDEX] Field koordinat (Baris ${stepObj.row || 1}, Kolom ${stepObj.col || 1}) gagal diisi | Data: ${v} | Alasan: [FILL_REASON]`
    };
  }
  if (t === "focus") {
    const lbl = stepObj.label || "(tanpa label)";
    return {
      cond: "[FILL_OK] == False",
      condTree: { logic: "AND", not: false, items: [{ kind: "cond", not: false, left: "[FILL_OK]", op: "==", right: "False" }] },
      msg: `[ROW_INDEX] Field fokus '${lbl}' tidak ditemukan di layar | Alasan: [FILL_REASON]`
    };
  }
  if (t === "cursor_at") {
    return {
      cond: "[CURSOR_OK] == False",
      condTree: { logic: "AND", not: false, items: [{ kind: "cond", not: false, left: "[CURSOR_OK]", op: "==", right: "False" }] },
      msg: `[ROW_INDEX] Gagal pindah kursor ke (Baris ${stepObj.row || 1}, Kolom ${stepObj.col || 1}) | Alasan: [CURSOR_REASON]`
    };
  }
  if (t === "cursor_text") {
    return {
      cond: "[CURSOR_OK] == False",
      condTree: { logic: "AND", not: false, items: [{ kind: "cond", not: false, left: "[CURSOR_OK]", op: "==", right: "False" }] },
      msg: `[ROW_INDEX] Teks target kursor '${stepObj.text || ""}' tidak ditemukan di layar | Alasan: [CURSOR_REASON]`
    };
  }
  if (t === "read_near") {
    const lbl = stepObj.label || "(tanpa label)";
    return {
      cond: "[READ_OK] == False",
      condTree: { logic: "AND", not: false, items: [{ kind: "cond", not: false, left: "[READ_OK]", op: "==", right: "False" }] },
      msg: `[ROW_INDEX] Field baca di dekat label '${lbl}' (target [${stepObj.var || "VDATA"}]) tidak ditemukan di layar | Alasan: [READ_REASON]`
    };
  }
  if (t === "read") {
    return {
      cond: "[READ_OK] == False",
      condTree: { logic: "AND", not: false, items: [{ kind: "cond", not: false, left: "[READ_OK]", op: "==", right: "False" }] },
      msg: `[ROW_INDEX] Gagal baca teks pada koordinat (Baris ${stepObj.row || 1}, Kolom ${stepObj.col || 1}, Len ${stepObj.len || 10}) ke [${stepObj.var || "VDATA"}] | Alasan: [READ_REASON]`
    };
  }
  if (t === "wait_text") {
    return {
      cond: "[WAIT_OK] == False",
      condTree: { logic: "AND", not: false, items: [{ kind: "cond", not: false, left: "[WAIT_OK]", op: "==", right: "False" }] },
      msg: `[ROW_INDEX] Teks '${stepObj.text || ""}' tidak ditemukan di layar hingga timeout ${stepObj.timeout || "10s"} | Alasan: [WAIT_REASON]`
    };
  }
  if (t === "wait_ready") {
    return {
      cond: "[SCREEN_READY] == False",
      condTree: { logic: "AND", not: false, items: [{ kind: "cond", not: false, left: "[SCREEN_READY]", op: "==", right: "False" }] },
      msg: `[ROW_INDEX] Layar AS/400 belum siap input (OIA) hingga timeout ${stepObj.timeout || "15000"}ms | Status OIA: [OIA_STATUS]`
    };
  }
  if (t === "lookup") {
    const mDesc = (stepObj.matches || []).map(m => `${m.col || "?"}=${m.val || ""}`).filter(Boolean).join(", ") || "-";
    return {
      cond: "[LOOKUP_OK] == False",
      condTree: { logic: "AND", not: false, items: [{ kind: "cond", not: false, left: "[LOOKUP_OK]", op: "==", right: "False" }] },
      msg: `[ROW_INDEX] Data tidak ditemukan pada lookup tabel [${stepObj.table || ""}] (Syarat: ${mDesc})`
    };
  }
  if (t === "send_email") {
    return {
      cond: "[MAIL_OK] == False",
      condTree: { logic: "AND", not: false, items: [{ kind: "cond", not: false, left: "[MAIL_OK]", op: "==", right: "False" }] },
      msg: `[ROW_INDEX] Pengiriman email OWA ke '${stepObj.to || ""}' gagal | Alasan: [MAIL_REASON]`
    };
  }
  if (t === "zip_files") {
    return {
      cond: 'trim([LAST_ZIP_FILE]) == ""',
      condTree: { logic: "AND", not: false, items: [{ kind: "cond", not: false, left: "[LAST_ZIP_FILE]", op: "is_empty", right: "" }] },
      msg: `[ROW_INDEX] File ZIP tidak terbentuk karena tidak ada file untuk '${stepObj.files || ""}'`
    };
  }
  return {
    cond: "[HAS_ERROR] == True",
    condTree: { logic: "AND", not: false, items: [{ kind: "cond", not: false, left: "[HAS_ERROR]", op: "==", right: "True" }] },
    msg: `[ROW_INDEX] Terjadi kendala pada langkah '${t}' | Baris 24 layar: [LAST_LINE24]`
  };
}

function buildAutoGuardCard(stepObj) {
  const spec = getAutoGuardSpec(stepObj);
  return {
    type: "if",
    cond: spec.cond,
    condMode: "builder",
    condTree: spec.condTree,
    thenSteps: [
      { type: "log", msg: spec.msg }
    ],
    elseSteps: []
  };
}

function insertAutoGuardBelow(list, idx, stepObj) {
  const guardCard = buildAutoGuardCard(stepObj);
  pushUndoSnapshot();
  list.splice(idx + 1, 0, guardCard);
  renderEditor();
  onAfterStepChange();
  toast(`Guard IF (${guardCard.cond}) dengan aksi log disisipkan di bawah '${stepObj.type}:'.`);
}

function maybeAppendAutoGuard(targetList, addedStep) {
  // Guard IF hanya ditambahkan secara manual saat pengguna klik ikon perisai pada kartu.
  return false;
}

function setPickerTarget(listRef, label) { activePickerTarget = { listRef, label }; document.getElementById("picker-target-lbl").textContent = label; renderEditor(); }
function clearPickerTarget() { activePickerTarget = null; const el = document.getElementById("picker-target-lbl"); if (el) el.textContent = "Root Block"; renderEditor(); }
function getEffectiveTargetList() { return activePickerTarget?.listRef || getActiveStepList(); }

function onStepSearchInput(val) { stepSearchQuery = (val || "").trim().toLowerCase(); renderEditor(); }
function stepMatchesQuery(s, q) {
  if (!q) return true;
  const def = CMD_DEFS.find(d => d.type === s.type);
  const parts = [s.type, def?.label || "", def?.desc || ""];
  for (const [, v] of Object.entries(s)) {
    if (typeof v === "string" || typeof v === "number") parts.push(String(v));
  }
  if (parts.join(" ").toLowerCase().includes(q)) return true;
  if (Array.isArray(s.thenSteps) && s.thenSteps.some(c => stepMatchesQuery(c, q))) return true;
  if (Array.isArray(s.elseSteps) && s.elseSteps.some(c => stepMatchesQuery(c, q))) return true;
  if (Array.isArray(s.steps) && s.steps.some(c => stepMatchesQuery(c, q))) return true;
  return false;
}

function getActiveStepList() {
  if (!cfgObj) return null;
  if (activeSection === "setup") return cfgObj.setup;
  if (activeSection === "loop") return cfgObj.loop;
  if (activeSection === "end") return cfgObj.end;
  if (activeSection === "on_error") return cfgObj.on_error;
  if (activeSection.startsWith("sub:")) return cfgObj.subs[activeSection.slice(4)];
  return null;
}

function syncDynamicVisibility() {
  const isDesTab = activeMainTab === "designer";
  const railTools = document.getElementById("rail-designer-tools");
  const railSpacer = document.getElementById("rail-empty-spacer");
  const railDesOnly = document.getElementById("rail-designer-design-only");
  if (railTools) railTools.classList.toggle("active", isDesTab);
  if (railSpacer) railSpacer.style.display = isDesTab ? "none" : "block";
  if (railDesOnly) railDesOnly.style.display = (isDesTab && designerWorkspaceMode !== "debug") ? "flex" : "none";

  if (!cfgObj) return;
  const h = cfgObj.headers || {};
  const mode = String(h.mode || "none").toLowerCase();
  const hasModeData = ["excel", "csv", "txt"].includes(mode);
  const hasSourcePath = !!String(h.source_path || "").trim();
  const loopCnt = countStepsRecursive(cfgObj.loop);
  const errCnt = countStepsRecursive(cfgObj.on_error);
  const tblCnt = (cfgObj.tables || []).length;

  const showLoopTab = hasModeData || loopCnt > 0 || activeSection === "loop";
  const loopTab = document.getElementById("sec-tab-loop");
  if (loopTab) loopTab.style.display = showLoopTab ? "inline-flex" : "none";
  const ddLoop = document.getElementById("dd-item-loop");
  if (ddLoop) ddLoop.style.display = showLoopTab ? "none" : "flex";

  const showTblTab = tblCnt > 0 || activeSection === "tables";
  const tblTab = document.getElementById("sec-tab-tables");
  if (tblTab) tblTab.style.display = showTblTab ? "flex" : "none";
  const ddTbl = document.getElementById("dd-item-tables");
  if (ddTbl) ddTbl.style.display = showTblTab ? "none" : "flex";

  const errEl = document.getElementById("sec-item-on_error");
  if (errEl) errEl.style.display = (errCnt > 0 || activeSection === "on_error") ? "inline-flex" : "none";

  const subPill = document.getElementById("sec-active-sub-pill");
  if (subPill) {
    if (activeSection.startsWith("sub:")) {
      const sn = activeSection.slice(4);
      const cnt = countStepsRecursive(cfgObj?.subs?.[sn] || []);
      subPill.innerHTML = `&#402; ${escAttr(sn)} <span class="sec-cnt">${cnt}</span>`;
      subPill.style.display = "inline-flex";
    } else {
      subPill.style.display = "none";
    }
  }

  // Dynamic Left Rail 'Data Preview' button + By-Click-Only Live Data Preview Strip
  const canShowDataPreview = hasModeData && hasSourcePath;
  if (!canShowDataPreview) dataPreviewOpen = false;
  const railPrevBtn = document.getElementById("btn-rail-data-preview");
  if (railPrevBtn) {
    railPrevBtn.style.display = canShowDataPreview ? "flex" : "none";
    railPrevBtn.classList.toggle("btn-blue", dataPreviewOpen && canShowDataPreview);
  }
  const excelStrip = document.getElementById("live-excel-strip");
  if (excelStrip) {
    const showStrip = hasModeData && hasSourcePath && dataPreviewOpen && activeSection !== "header" && activeSection !== "tables";
    excelStrip.style.display = showStrip ? "flex" : "none";
  }

  // Dynamic Excel Template menu item
  const tplBtn = document.getElementById("btn-menu-excel-tpl");
  if (tplBtn) tplBtn.style.display = hasModeData ? "flex" : "none";

  // Dynamic Debug Scope "Full (Row 1)" option
  const optRow1 = document.getElementById("dbg-opt-row1");
  const dbgScope = document.getElementById("dbg-scope-sel");
  if (optRow1) {
    optRow1.style.display = hasModeData ? "" : "none";
    optRow1.disabled = !hasModeData;
    if (!hasModeData && dbgScope && dbgScope.value === "full_row1") {
      dbgScope.value = "full_none";
    }
  }
}

let dataPreviewOpen = false;

function toggleDataPreviewFromRail() {
  if (!cfgObj) return;
  if (designerWorkspaceMode === "debug") setDesignerWorkspaceMode("design");
  if (activeSection === "header" || activeSection === "tables") {
    const fallback = (cfgObj?.loop?.length || 0) > 0 ? "loop" : "setup";
    selectSection(fallback);
  }
  dataPreviewOpen = !dataPreviewOpen;
  syncDynamicVisibility();
  if (dataPreviewOpen) {
    excelStripUserCollapsed = false;
    setLiveExcelStripCollapsed(false);
    loadLiveExcelStrip(false, true);
  }
}

function closeDataPreviewPanel() {
  dataPreviewOpen = false;
  syncDynamicVisibility();
}

function openPaletteFromRail() {
  if (designerWorkspaceMode === "debug") setDesignerWorkspaceMode("design");
  if (!getEffectiveTargetList()) {
    const mode = String(cfgObj?.headers?.mode || "none").toLowerCase();
    const fallback = (["excel", "csv", "txt"].includes(mode) && (cfgObj?.loop?.length || 0) > 0) ? "loop" : "setup";
    selectSection(fallback);
  }
  openPalette(null);
}

function openSnippetFromRail() {
  if (designerWorkspaceMode === "debug") setDesignerWorkspaceMode("design");
  if (!getEffectiveTargetList()) {
    const mode = String(cfgObj?.headers?.mode || "none").toLowerCase();
    const fallback = (["excel", "csv", "txt"].includes(mode) && (cfgObj?.loop?.length || 0) > 0) ? "loop" : "setup";
    selectSection(fallback);
  }
  openSnippetModal();
}

function reconcileUseAuthSteps(stepsArr, forceRebindMissing = false) {
  if (!Array.isArray(stepsArr) || !authAliasList.length) return false;
  let changed = false;
  const walk = (arr) => {
    for (const st of (arr || [])) {
      if (!st || typeof st !== "object") continue;
      if (st.type === "use_auth") {
        const cur = String(st.alias || "").trim();
        const missing = !cur || !authAliasList.includes(cur);
        if (missing && (forceRebindMissing || authAliasList.length === 1)) {
          st.alias = authAliasList[0];
          changed = true;
        }
      }
      if (Array.isArray(st.thenSteps)) walk(st.thenSteps);
      if (Array.isArray(st.elseSteps)) walk(st.elseSteps);
      if (Array.isArray(st.steps)) walk(st.steps);
    }
  };
  walk(stepsArr);
  return changed;
}

function selectSection(sec) {
  if (designerWorkspaceMode === "debug" && (sec === "header" || sec === "tables")) {
    setDesignerWorkspaceMode("design");
  }
  activeSection = sec; activePickerTarget = null; stepSearchQuery = "";
  const sInp = document.getElementById("step-search-input"); if (sInp) sInp.value = "";
  const lbl = document.getElementById("picker-target-lbl"); if (lbl) lbl.textContent = "Root Block";
  document.querySelectorAll(".des-sec-tab[data-sec], .rail-sub-btn[data-sec]").forEach(el => el.classList.toggle("active", el.getAttribute("data-sec") === sec));
  renderSubList(); renderEditor(); syncDynamicVisibility(); syncAllButtonStates();
}

function countStepsRecursive(steps) {
  let n = 0;
  for (const s of (steps || [])) {
    n += 1;
    if (Array.isArray(s.thenSteps)) n += countStepsRecursive(s.thenSteps);
    if (Array.isArray(s.elseSteps)) n += countStepsRecursive(s.elseSteps);
    if (Array.isArray(s.steps)) n += countStepsRecursive(s.steps);
  }
  return n;
}

function updateSidebarCounts() {
  if (!cfgObj) return;
  const setCnt = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = String(v); };
  setCnt("cnt-tables", (cfgObj.tables || []).length);
  setCnt("cnt-setup", countStepsRecursive(cfgObj.setup));
  setCnt("cnt-loop", countStepsRecursive(cfgObj.loop));
  setCnt("cnt-end", countStepsRecursive(cfgObj.end));
  setCnt("cnt-on_error", countStepsRecursive(cfgObj.on_error));
  setCnt("cnt-subs", Object.keys(cfgObj.subs || {}).length);
  document.querySelectorAll(".des-sec-tab[data-sec], .rail-sub-btn[data-sec]").forEach(el => el.classList.toggle("active", el.getAttribute("data-sec") === activeSection));
  syncDynamicVisibility();
}

function renderSubList() {
  updateSidebarCounts();
  const listEl = document.getElementById("sub-list");
  if (!listEl) return;
  const names = Object.keys(cfgObj?.subs || {});
  if (!names.length) {
    listEl.innerHTML = '<div style="padding:5px 9px;font-size:11px;color:var(--muted);">No subflows yet</div>';
    return;
  }
  listEl.innerHTML = names.map(name => {
    const cnt = countStepsRecursive(cfgObj?.subs?.[name] || []);
    const isAct = activeSection === "sub:" + name;
    return `
    <div class="rail-sub-btn${isAct ? " active" : ""}" onclick="selectSection('sub:${escJsStr(name)}')" title="Buka subflow [SUB: ${escAttr(name)}]">
      <span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">&#402; ${escAttr(name)}</span>
      <span class="row" style="gap:4px;flex-shrink:0;">
        <span class="sec-cnt">${cnt}</span>
        <span class="rail-sub-del" title="Hapus subflow ini" onclick="event.stopPropagation();deleteSub('${escJsStr(name)}')">&#10005;</span>
      </span>
    </div>`;
  }).join("");
}

function renderChips() {
  const wrap = document.getElementById("var-chips"); if (!wrap) return;
  const outer = document.getElementById("var-chips-wrap");
  const btn = document.getElementById("btn-var-chips");
  if (outer) outer.style.display = chipsCollapsed ? "none" : "block";
  if (btn) btn.classList.toggle("is-on", !chipsCollapsed);
  wrap.style.display = chipsCollapsed ? "none" : "flex";
  const choices = getVarChoicesForSelect();
  const tblNames = (cfgObj?.tables || []).map(t => t.name).filter(Boolean);
  let html = "";
  for (const c of choices) {
    const isBuilt = BUILTIN_VARS.includes(c);
    html += `<span class="var-chip${isBuilt ? " is-builtin" : ""}" onclick="insertChip('[${escJsStr(c)}]')">[${escAttr(c)}]</span>`;
  }
  for (const t of tblNames) {
    html += `<span class="var-chip is-table" onclick="insertChip('[${escJsStr(t)}]')">[${escAttr(t)}]</span>`;
  }
  wrap.innerHTML = html;
}
function toggleChipsCollapse() { closeAllDropdownMenus(); chipsCollapsed = !chipsCollapsed; renderChips(); }
function insertChip(token) {
  if (!lastFocusedInput) { toast("Klik dulu salah satu kotak input di kartu langkah.", true); return; }
  const el = lastFocusedInput, s = el.selectionStart ?? el.value.length, e = el.selectionEnd ?? el.value.length;
  el.value = el.value.slice(0, s) + token + el.value.slice(e);
  el.dispatchEvent(new Event("input", { bubbles: true })); el.focus();
}

function containsStepRef(containerStep, candidate) {
  if (!containerStep || !candidate) return false;
  if (containerStep === candidate) return true;
  const kids = [
    ...(Array.isArray(containerStep.thenSteps) ? containerStep.thenSteps : []),
    ...(Array.isArray(containerStep.elseSteps) ? containerStep.elseSteps : []),
    ...(Array.isArray(containerStep.steps) ? containerStep.steps : [])
  ];
  return kids.some(k => containsStepRef(k, candidate));
}

function renderEditor() {
  if (!cfgObj) return;
  updateSidebarCounts();
  syncBulkBar();
  const area = document.getElementById("editor-area");
  const stepBar = document.getElementById("step-add-bar");
  const tblBar = document.getElementById("table-add-bar");
  const chipsWrap = document.getElementById("var-chips-wrap");
  const varHead = document.getElementById("canvas-var-head");
  const titleEl = document.getElementById("sec-title");

  if (activeSection === "header") {
    if (titleEl) titleEl.textContent = "Settings";
    if (stepBar) stepBar.style.display = "none";
    if (tblBar) tblBar.style.display = "none";
    if (chipsWrap) chipsWrap.style.display = "none";
    if (varHead) varHead.style.display = "none";
    const h = cfgObj.headers;
    const curMode = String(h.mode || "none").toLowerCase();
    const isDataMode = ["excel", "csv", "txt"].includes(curMode);
    const isExcel = curMode === "excel";
    const curSess = String(h.session || "A").toUpperCase();
    const curEmu = String(h.emulator || "auto").toLowerCase();
    const showWsProfile = curSess === "AUTO" || h.auto_launch === "yes" || !!String(h.ws_profile || "").trim();
    const sessOpts = [
      `<option value="AUTO" ${curSess === "AUTO" ? "selected" : ""}>AUTO (.ws / .hod)</option>`,
      ...["A", "B", "C", "D", "E", "F", "G", "H"].map(l => `<option value="${l}" ${curSess === l ? "selected" : ""}>Session ${l}</option>`)
    ].join("");
    area.innerHTML = `
      <div class="card">
        <h3>5250 Connection (PCOMM / IBM ACS)</h3>
        <div class="grid-4">
          <div><label title="Mode sumber data: Excel (.xlsx), CSV (.csv), Text (.txt), atau None (tanpa loop data)">Data Mode</label><select onchange="pushUndoSnapshot();cfgObj.headers.mode=this.value;renderEditor();syncDynamicVisibility();loadLiveExcelStrip(false);onAfterStepChange()" title="Excel (.xlsx) | CSV (.csv) | Text (.txt) | None (tanpa loop)"><option value="excel" ${curMode === "excel" ? "selected" : ""}>Excel</option><option value="csv" ${curMode === "csv" ? "selected" : ""}>CSV</option><option value="txt" ${curMode === "txt" ? "selected" : ""}>Text</option><option value="none" ${curMode === "none" ? "selected" : ""}>None</option></select></div>
          <div><label title="Pilih mesin emulator 5250: Auto mendeteksi PCOMM dan IBM ACS secara otomatis">Emulator</label><select onchange="pushUndoSnapshot();cfgObj.headers.emulator=this.value;onAfterStepChange()" title="Auto = deteksi otomatis PCOMM &amp; IBM ACS | PCOMM = khusus PC5250 COM | IBM ACS = khusus IBM i ACS (EHLLAPI)"><option value="auto" ${curEmu !== "pcomm" && curEmu !== "acs" ? "selected" : ""}>Auto (PCOMM/ACS)</option><option value="pcomm" ${curEmu === "pcomm" ? "selected" : ""}>PCOMM</option><option value="acs" ${curEmu === "acs" ? "selected" : ""}>IBM ACS</option></select></div>
          <div><label title="Huruf sesi 5250 tujuan, atau AUTO (.ws / .hod) untuk meluncurkan emulator baru otomatis">5250 Session</label><select onchange="pushUndoSnapshot();cfgObj.headers.session=this.value;if(this.value==='AUTO')cfgObj.headers.auto_launch='yes';renderEditor();onAfterStepChange()" title="Pilih huruf sesi A-H atau AUTO (.ws / .hod) untuk meluncurkan profil .ws/.hod baru otomatis">${sessOpts}</select></div>
          <div><label title="Otomatis luncurkan file profil .ws / .hod jika sesi belum terbuka">Auto-Launch</label><select onchange="pushUndoSnapshot();cfgObj.headers.auto_launch=this.value;renderEditor();onAfterStepChange()" title="Yes = otomatis buka file profil .ws/.hod saat mulai | No = pakai sesi yang sudah terbuka"><option value="no" ${h.auto_launch !== "yes" ? "selected" : ""}>No</option><option value="yes" ${h.auto_launch === "yes" ? "selected" : ""}>Yes</option></select></div>
        </div>
        <div class="${showWsProfile ? "grid-3" : "grid-2"} mt-8">
          <div><label>Credentials Vault (<code>auth_path</code>)</label><div class="row"><input type="text" value="${escAttr(h.auth_path)}" placeholder="spv\\auth.enc" oninput="cfgObj.headers.auth_path=this.value;onAfterStepChange(false)"><button class="btn btn-sm" onclick="browseHdr('auth_path','auth')">Browse</button></div></div>
          ${showWsProfile ? `<div><label>Emulator Profile (<code>.ws / .hod</code>)</label><div class="row"><input type="text" value="${escAttr(h.ws_profile)}" placeholder="e.g. session_a.ws or session_a.hod" oninput="cfgObj.headers.ws_profile=this.value;onAfterStepChange(false)"><button class="btn btn-sm" onclick="browseHdr('ws_profile','ws')">Browse</button></div></div>` : ""}
          <div><label title="Otomatis tutup sesi emulator 5250 setelah proses selesai">Close on Finish</label><select onchange="pushUndoSnapshot();cfgObj.headers.auto_close=this.value;onAfterStepChange()" title="Yes = tutup emulator saat selesai | No = biarkan tetap terbuka"><option value="no" ${h.auto_close !== "yes" ? "selected" : ""}>No</option><option value="yes" ${h.auto_close === "yes" ? "selected" : ""}>Yes</option></select></div>
        </div>
      </div>

      ${isDataMode ? `
      <div class="card mt-10">
        <h3>Data File (${curMode.toUpperCase()})</h3>
        <div class="${isExcel ? "grid-2" : ""}">
          <div><label>Source File (<code>source_path</code>${isExcel ? ", optional" : ""})</label><div class="row"><input type="text" value="${escAttr(h.source_path)}" placeholder="${isExcel ? "Empty = Output-Only Excel (e.g. data\\data.xlsx)" : "e.g. data\\input." + curMode}" oninput="cfgObj.headers.source_path=this.value;syncDynamicVisibility();onAfterStepChange(false)"><button class="btn btn-sm" onclick="browseHdr('source_path','data')">Browse</button></div></div>
          ${isExcel ? `<div><label>Source Sheet (<code>source_sheet</code>)</label><input type="text" value="${escAttr(h.source_sheet)}" placeholder="Empty = first non-Summary sheet" oninput="cfgObj.headers.source_sheet=this.value;onAfterStepChange(false)"></div>` : ""}
        </div>
        <div class="${isExcel ? "grid-2" : ""} mt-8">
          <div><label>Output File (same = Update Source File)</label><div class="row"><input type="text" value="${escAttr(h.output_path)}" placeholder="${isExcel ? "e.g. data\\data.xlsx" : "Optional output path"}" oninput="cfgObj.headers.output_path=this.value;onAfterStepChange(false)"><button class="btn btn-sm" onclick="browseHdr('output_path','excel')">Browse</button></div></div>
          ${isExcel ? `<div><label>Output Sheet (<code>output_sheet</code>)</label><input type="text" value="${escAttr(h.output_sheet)}" placeholder="Empty = same as Source Sheet (or Hasil)" oninput="cfgObj.headers.output_sheet=this.value;onAfterStepChange(false)"></div>` : ""}
        </div>
        ${isExcel ? `
        <div class="grid-2 mt-8">
          <div><label title="Otomatis buat salinan cadangan Excel sebelum menimpa hasil">Auto-Backup Excel</label><select onchange="pushUndoSnapshot();cfgObj.headers.auto_backup_excel=this.value;onAfterStepChange()" title="Yes = cadangkan Excel sebelum jalan | No = tanpa backup"><option value="yes" ${h.auto_backup_excel !== "no" ? "selected" : ""}>Yes</option><option value="no" ${h.auto_backup_excel === "no" ? "selected" : ""}>No</option></select></div>
          <div><label title="Lewati baris Excel yang sudah memenuhi aturan selesai (teks, tidak kosong, atau sudah ada gambar)">Skip Completed Rows</label><select onchange="pushUndoSnapshot();cfgObj.headers.skip_if_done=this.value;renderEditor();onAfterStepChange()" title="Yes = lewati baris yang sudah selesai | No = proses ulang semua baris"><option value="yes" ${h.skip_if_done === "yes" ? "selected" : ""}>Yes</option><option value="no" ${h.skip_if_done !== "yes" ? "selected" : ""}>No</option></select></div>
        </div>
        ${h.skip_if_done === "yes" ? (() => {
          const sCond = String(h.skip_condition || "value").toLowerCase();
          return `<div class="pill-box mt-8" style="padding:8px 10px;">
            <div class="${sCond === "value" ? "grid-3" : "grid-2"}">
              <div><label title="1 atau beberapa nama kolom (pisah koma, mis. STATUS atau BEFORE, AFTER — semua kolom harus terpenuhi)">Check Column(s)</label><input type="text" value="${escAttr(h.skip_check_cols || "STATUS")}" placeholder="e.g. STATUS or BEFORE, AFTER" oninput="cfgObj.headers.skip_check_cols=this.value;onAfterStepChange(false)"></div>
              <div><label title="Cara menentukan baris sudah selesai: cocok nilai teks, sel terisi, sudah ada gambar tertanam, atau keduanya">Skip Condition</label><select onchange="pushUndoSnapshot();cfgObj.headers.skip_condition=this.value;renderEditor();onAfterStepChange()"><option value="value" ${sCond === "value" ? "selected" : ""}>Value Matches</option><option value="not_empty" ${sCond === "not_empty" ? "selected" : ""}>Not Empty</option><option value="has_image" ${sCond === "has_image" ? "selected" : ""}>Has Image</option><option value="not_empty_or_image" ${sCond === "not_empty_or_image" ? "selected" : ""}>Not Empty or Image</option></select></div>
              ${sCond === "value" ? `<div><label title="Daftar teks penanda sukses dipisah koma (tidak peka huruf besar/kecil)">Done Values</label><input type="text" value="${escAttr(h.skip_done_values || "BERHASIL, OK, DONE, SUKSES")}" placeholder="BERHASIL, OK, DONE" oninput="cfgObj.headers.skip_done_values=this.value;onAfterStepChange(false)"></div>` : ""}
            </div>
            <div class="hint mt-6">Bila lebih dari 1 kolom (mis. <code>BEFORE, AFTER</code>), baris baru di-skip bila <b>semua</b> kolom terpenuhi agar baris setengah jalan tetap diproses.</div>
          </div>`;
        })() : ""}` : ""}
      </div>` : `
      <div class="card mt-10">
        <h3>Output Excel (Optional)</h3>
        <div class="grid-2">
          <div><label title="Opsional: isi path file Excel (.xlsx) untuk menyimpan hasil perintah save:, save_img:, atau read_subfile: tanpa file sumber">Output Excel File (<code>output_path</code>)</label><div class="row"><input type="text" value="${escAttr(h.output_path)}" placeholder="Empty = no Excel output (e.g. data\\hasil.xlsx)" oninput="cfgObj.headers.output_path=this.value;onAfterStepChange(false)"><button class="btn btn-sm" onclick="browseHdr('output_path','excel')">Browse</button></div></div>
          <div><label title="Nama sheet hasil di file Excel output (kosong = Hasil)">Output Sheet (<code>output_sheet</code>)</label><input type="text" value="${escAttr(h.output_sheet)}" placeholder="Empty = Hasil" oninput="cfgObj.headers.output_sheet=this.value;onAfterStepChange(false)"></div>
        </div>
        <div class="hint mt-6">Opsional: isi bila mode <b>None</b> ingin membuat file Excel hasil (misal menyimpan gambar <code>save_img:</code>, nilai <code>save:</code>, atau tabel <code>read_subfile:</code>) tanpa file Excel sumber.</div>
      </div>`}

      <div class="card mt-10">
        <h3>Timing &amp; Hotkeys</h3>
        <div class="grid-4">
          <div><label>OIA Timeout (ms)</label><input type="text" value="${escAttr(h.default_timeout)}" placeholder="15000" oninput="cfgObj.headers.default_timeout=this.value;onAfterStepChange(false)"></div>
          <div><label>Settle Delay (ms)</label><input type="text" value="${escAttr(h.settle_ms)}" placeholder="200" oninput="cfgObj.headers.settle_ms=this.value;onAfterStepChange(false)"></div>
          <div><label>Pause Hotkey</label><input type="text" value="${escAttr(h.pause_hotkey || "SHIFT+F9")}" placeholder="SHIFT+F9" oninput="cfgObj.headers.pause_hotkey=this.value;onAfterStepChange(false)"></div>
          <div><label>Stop Hotkey</label><input type="text" value="${escAttr(h.emergency_hotkey)}" placeholder="SHIFT+ESC" oninput="cfgObj.headers.emergency_hotkey=this.value;onAfterStepChange(false)"></div>
        </div>

        <details class="adv-accordion">
          <summary>Folders, Screenshot Mode &amp; Email Defaults</summary>
          <div class="adv-accordion-body">
            <div class="grid-3">
              <div><label>Activity Log Folder</label><input type="text" value="${escAttr(h.log_dir)}" oninput="cfgObj.headers.log_dir=this.value;onAfterStepChange(false)"></div>
              <div><label>Normal Capture Folder</label><input type="text" value="${escAttr(h.capture_log_dir)}" oninput="cfgObj.headers.capture_log_dir=this.value;onAfterStepChange(false)"></div>
              <div><label>Error Capture Folder</label><input type="text" value="${escAttr(h.error_log_dir)}" oninput="cfgObj.headers.error_log_dir=this.value;onAfterStepChange(false)"></div>
              <div><label>Screen Dump Folder (.txt)</label><input type="text" value="${escAttr(h.dump_log_dir)}" oninput="cfgObj.headers.dump_log_dir=this.value;onAfterStepChange(false)"></div>
              <div><label>Audit Pack Folder (.zip)</label><input type="text" value="${escAttr(h.audit_pack_dir)}" oninput="cfgObj.headers.audit_pack_dir=this.value;onAfterStepChange(false)"></div>
              ${isExcel ? `<div><label>Excel Backup Folder</label><input type="text" value="${escAttr(h.backup_dir)}" oninput="cfgObj.headers.backup_dir=this.value;onAfterStepChange(false)"></div>` : ""}
            </div>
            <div class="grid-3 mt-8">
              <div><label title="Mode gambar tangkapan layar PNG: 5250 Color = warna asli 5250 aman saat minimized | Classic = hijau/merah ringan">Screenshot Mode</label>
                <select onchange="pushUndoSnapshot();cfgObj.headers.capture_mode=this.value;onAfterStepChange()" title="5250 Color = warna 5250 lengkap | Classic = render hijau/merah klasik">
                  <option value="render_color" ${h.capture_mode !== "render" ? "selected" : ""}>5250 Color</option>
                  <option value="render" ${h.capture_mode === "render" ? "selected" : ""}>Classic</option>
                </select>
              </div>
              <div><label title="Profil pengirim Outlook Web (OWA) bawaan dari tab Assets">Default Email (OWA)</label>
                <select onchange="pushUndoSnapshot();cfgObj.headers.mail_profile=this.value;onAfterStepChange()" title="Profil pengirim OWA bawaan; kosong/Default = pakai profil pertama di tab Assets">
                  <option value="">Default</option>
                  ${mailProfilesCache.map(mp => `<option value="${escAttr(mp.alias)}" ${mp.alias === (h.mail_profile || "") ? "selected" : ""}>${escAttr(mp.alias)} (${mp.has_session ? "Ready" : "Login"})</option>`).join("")}
                </select>
              </div>
              <div><label>Mail Auto-ZIP Folder</label><input type="text" value="${escAttr(h.mail_pack_dir || "logs\\mail_pack")}" oninput="cfgObj.headers.mail_pack_dir=this.value;onAfterStepChange(false)"></div>
            </div>
            <div class="grid-3 mt-8" style="border-top:1px dashed var(--border);padding-top:8px;">
              <div><label title="Rekam layar 24x80 terus-menerus di setiap aksi tombol, fill, type, scroll &amp; error ke file .txt (password otomatis disensor)">Screen Activity Trace (24&times;80)</label>
                <select onchange="pushUndoSnapshot();cfgObj.headers.screen_trace=this.value;renderEditor();onAfterStepChange()">
                  <option value="no" ${!["yes","on","true","1"].includes(String(h.screen_trace || "no").toLowerCase()) ? "selected" : ""}>Off</option>
                  <option value="yes" ${["yes","on","true","1"].includes(String(h.screen_trace || "no").toLowerCase()) ? "selected" : ""}>On (Rekam Semua Aksi)</option>
                </select>
              </div>
              ${["yes","on","true","1"].includes(String(h.screen_trace || "no").toLowerCase()) ? `
                <div><label>Screen Trace Folder (.txt)</label><input type="text" value="${escAttr(h.screen_trace_dir || "logs\\screen_trace")}" oninput="cfgObj.headers.screen_trace_dir=this.value;onAfterStepChange(false)"></div>
                <div><label title="Batas aman jumlah frame per job (0 = tanpa batas)">Max Trace Frames (0=Unlimited)</label><input type="text" value="${escAttr(h.screen_trace_max_frames || "5000")}" placeholder="5000" oninput="cfgObj.headers.screen_trace_max_frames=this.value;onAfterStepChange(false)"></div>
              ` : ""}
            </div>
          </div>
        </details>
      </div>`;
    syncAllButtonStates();
    return;
  }

  if (activeSection === "tables") {
    if (titleEl) titleEl.textContent = "Reference Tables ([TABLE])";
    if (stepBar) stepBar.style.display = "none";
    if (tblBar) tblBar.style.display = "flex";
    if (chipsWrap) chipsWrap.style.display = "none";
    if (varHead) varHead.style.display = "none";
    renderTablesSection();
    return;
  }

  const secMap = { setup: "[SETUP]", loop: "[LOOP]", end: "[END]", on_error: "[ON_ERROR] (Error Handler)" };
  if (titleEl) titleEl.textContent = activeSection.startsWith("sub:") ? `[SUB: ${activeSection.slice(4)}]` : (secMap[activeSection] || activeSection);
  if (stepBar) stepBar.style.display = "flex";
  if (tblBar) tblBar.style.display = "none";
  if (chipsWrap) chipsWrap.style.display = "block";
  if (varHead) varHead.style.display = "block";
  renderChips();
  syncBulkBar();

  const list = getActiveStepList();
  syncHideDisabledUI();
  area.innerHTML = "";
  if (!list) return;
  if (!list.length) {
    area.innerHTML = '<div class="card" style="text-align:center;color:var(--muted);padding:28px;">No steps in this block yet. Click <b>+ Add Action</b> in the left sidebar, or drag/select text on <b>Screen Picker 5250</b>.</div>';
    return;
  }
  updateBreakpointCountUI();
  const container = buildStepContainerDOM(list, null, titleEl ? titleEl.textContent : activeSection, stepSearchQuery, activeSection);
  if (!container.childNodes.length && stepSearchQuery) {
    area.innerHTML = `<div class="card" style="text-align:center;color:var(--muted);padding:22px;">No steps match "<b>${escAttr(stepSearchQuery)}</b>".</div>`;
    return;
  }
  if (!container.childNodes.length && hideDisabledSteps && list.length) {
    area.innerHTML = `<div class="card" style="text-align:center;color:var(--muted);padding:22px;">All <b>${list.length}</b> step(s) in this block are disabled (OFF) and hidden.<div style="margin-top:10px;"><button class="btn btn-sm btn-primary" onclick="toggleHideDisabledSteps()">Show Disabled Steps</button></div></div>`;
    return;
  }
  area.appendChild(container);
  syncBulkBar();
}

function attachNestedDropZone(boxEl, targetList, ownerStepObj) {
  boxEl.addEventListener("dragover", (e) => {
    if (!draggedRef || !draggedRef.list) return;
    if (ownerStepObj && containsStepRef(draggedRef.step, ownerStepObj)) return;
    e.preventDefault();
    e.stopPropagation();
    clearDropHighlightsOnly();
    boxEl.classList.add("drop-zone-over");
  });
  boxEl.addEventListener("drop", (e) => {
    e.preventDefault();
    e.stopPropagation();
    e.stopImmediatePropagation();
    const ref = draggedRef;
    if (!ref || !ref.list) { clearAllDragVisuals(); return; }
    if (ownerStepObj && containsStepRef(ref.step, ownerStepObj)) { clearAllDragVisuals(); return; }
    const [moved] = ref.list.splice(ref.index, 1);
    if (!moved) { clearAllDragVisuals(); return; }
    targetList.push(moved);
    clearAllDragVisuals();
    pushUndoSnapshot(); renderEditor(); onAfterStepChange();
  });
}

function normalizeDebugPathToSection(rawPath) {
  let p = String(rawPath || "");
  p = p.replace(/^sub:__DBG_SETUP__/, "setup")
       .replace(/^sub:__DBG_LOOP__/, "loop")
       .replace(/^sub:__DBG_END__/, "end")
       .replace(/^sub:__DBG_ONERR__/, "on_error");
  return p;
}

function buildStepContainerDOM(list, ownerStepObj, pathPrefix, filterQ, enginePathPrefix = "") {
  const wrap = document.createElement("div");
  wrap.className = "step-list-container";

  wrap.addEventListener("dragover", (e) => {
    if (!draggedRef || !draggedRef.list) return;
    if (ownerStepObj && containsStepRef(draggedRef.step, ownerStepObj)) return;
    e.preventDefault();
    e.stopPropagation();
    clearDropHighlightsOnly();
    const nb = wrap.closest(".nested-box");
    if (nb) nb.classList.add("drop-zone-over");
  });
  wrap.addEventListener("drop", (e) => {
    e.preventDefault();
    e.stopPropagation();
    e.stopImmediatePropagation();
    const ref = draggedRef;
    if (!ref || !ref.list) { clearAllDragVisuals(); return; }
    if (ownerStepObj && containsStepRef(ref.step, ownerStepObj)) { clearAllDragVisuals(); return; }
    const [moved] = ref.list.splice(ref.index, 1);
    if (!moved) { clearAllDragVisuals(); return; }
    list.push(moved);
    clearAllDragVisuals();
    pushUndoSnapshot(); renderEditor(); onAfterStepChange();
  });

  list.forEach((s, idx) => {
    if (hideDisabledSteps && s.disabled) return;
    if (filterQ && !stepMatchesQuery(s, filterQ)) return;
    const def = CMD_DEFS.find(d => d.type === s.type) || { cat: "flow", label: s.type, hint: "" };
    const isMuted = !!s.disabled;
    const isCollapsed = !!s._collapsed;

    const isSelected = selectedStepRefs.has(s);
    const stepEnginePath = enginePathPrefix ? `${enginePathPrefix}[${idx}]` : `[${idx}]`;
    const isBp = !!s.breakpoint;
    const isBpHit = !!currentDebugHitPath && normalizeDebugPathToSection(currentDebugHitPath) === stepEnginePath;
    const uMeta = getStepUnifiedMeta(s);
    const card = document.createElement("div");
    card.dataset.epath = stepEnginePath;
    card.className = `step-card ${uMeta.catCls}` + (isMuted ? " is-muted" : "") + (isCollapsed ? " is-collapsed" : "") + (filterQ ? " step-hit" : "") + (isBp ? " has-bp" : "") + (isBpHit ? " is-bp-hit" : "") + (isSelected ? " is-selected" : "");

    let handlePressed = false;
    card.draggable = false;

    card.addEventListener("dragstart", (e) => {
      if (!handlePressed) {
        e.preventDefault();
        return;
      }
      e.stopPropagation();
      draggedRef = { list, index: idx, step: s };
      lastDragClientY = e.clientY;
      card.classList.add("is-dragging");
      e.dataTransfer.effectAllowed = "move";
      e.dataTransfer.setData("text/plain", String(idx));
      startDragAutoScrollLoop();
    });

    card.addEventListener("dragend", (e) => {
      e.stopPropagation();
      handlePressed = false;
      card.draggable = false;
      clearAllDragVisuals();
    });

    card.addEventListener("dragover", (e) => {
      if (!draggedRef || !draggedRef.list || draggedRef.step === s) return;
      if (containsStepRef(draggedRef.step, s)) return;
      e.preventDefault();
      e.stopPropagation();
      clearDropHighlightsOnly();
      const rect = card.getBoundingClientRect();
      const topHalf = (e.clientY - rect.top) < rect.height / 2;
      card.dataset.dropHint = topHalf ? `Drop above #${idx + 1}` : `Drop below #${idx + 1}`;
      card.classList.toggle("drop-top", topHalf);
      card.classList.toggle("drop-bot", !topHalf);
    });

    card.addEventListener("drop", (e) => {
      e.preventDefault();
      e.stopPropagation();
      e.stopImmediatePropagation();
      const putBefore = card.classList.contains("drop-top");
      const ref = draggedRef;
      if (!ref || !ref.list || ref.step === s) { clearAllDragVisuals(); return; }
      if (containsStepRef(ref.step, s)) { clearAllDragVisuals(); return; }
      const [moved] = ref.list.splice(ref.index, 1);
      if (!moved) { clearAllDragVisuals(); return; }
      let targetIdx = list.indexOf(s);
      if (targetIdx < 0) targetIdx = list.length;
      else if (!putBefore) targetIdx += 1;
      list.splice(targetIdx, 0, moved);
      clearAllDragVisuals();
      pushUndoSnapshot(); renderEditor(); onAfterStepChange();
    });

    const head = document.createElement("div"); head.className = "step-head";
    const left = document.createElement("div"); left.className = "step-head-left";

    // 1. Multi-Select Checkbox (mendukung Shift+Klik untuk blok rentang kartu!)
    const selChk = document.createElement("input");
    selChk.type = "checkbox";
    selChk.className = "step-sel-chk";
    selChk.checked = isSelected;
    selChk.title = "Pilih kartu untuk aksi massal (Copy / Delete / Move / Run). Tahan Shift + Klik untuk blok beberapa kartu sekaligus!";
    selChk.onclick = (ev) => {
      ev.stopPropagation();
      onStepSelectToggle(list, idx, s, ev.shiftKey);
    };
    left.appendChild(selChk);

    // 2. Drag Handle
    const hdl = document.createElement("span"); hdl.className = "drag-handle"; hdl.title = "Tarik untuk memindahkan kartu (atau klik nomor # di samping untuk ubah urutan langsung)"; hdl.innerHTML = "&#8942;&#8942;";
    hdl.addEventListener("mousedown", (e) => {
      e.stopPropagation();
      handlePressed = true;
      card.draggable = true;
    });
    hdl.addEventListener("mouseup", (e) => {
      e.stopPropagation();
      handlePressed = false;
      card.draggable = false;
    });
    left.appendChild(hdl);

    // 3. Clickable Order Number Pill (#N -> ketik nomor baru + Enter untuk langsung pindah urutan!)
    const numPill = document.createElement("span");
    numPill.className = "step-num-pill";
    numPill.textContent = `#${idx + 1}`;
    numPill.title = "Klik nomor urut ini untuk langsung memindahkan posisi kartu (ketik angka lalu Enter, tanpa perlu drag)";
    numPill.onclick = (ev) => {
      ev.stopPropagation();
      if (list.length <= 1) return;
      const inp = document.createElement("input");
      inp.type = "number";
      inp.min = "1";
      inp.max = String(list.length);
      inp.value = String(idx + 1);
      inp.className = "step-num-input";
      inp.title = `Ketik posisi baru (1–${list.length}) lalu tekan Enter`;
      let committed = false;
      const finish = (apply) => {
        if (committed) return;
        committed = true;
        if (apply) {
          const targetNum = parseInt(inp.value, 10);
          if (!isNaN(targetNum) && targetNum >= 1 && targetNum <= list.length && targetNum !== idx + 1) {
            reorderStepToNumber(list, idx, targetNum);
            return;
          }
        }
        renderEditor();
      };
      inp.onkeydown = (ke) => {
        ke.stopPropagation();
        if (ke.key === "Enter") { ke.preventDefault(); finish(true); }
        else if (ke.key === "Escape") { ke.preventDefault(); finish(false); }
      };
      inp.onblur = () => finish(true);
      inp.onclick = (ce) => ce.stopPropagation();
      numPill.replaceWith(inp);
      inp.focus();
      inp.select();
    };
    left.appendChild(numPill);

    const hasGuardBelow = (list[idx + 1]?.type === "if");
    const niceTitle = CMD_TITLES[s.type] || def.label;
    const featPillsHTML = (uMeta.pills || []).map(p => `<span class="step-feat-pill${p.hi ? " is-hi" : ""}">${escAttr(p.txt)}</span>`).join("");
    left.insertAdjacentHTML("beforeend",
      `<span class="step-sub-badge ${uMeta.catCls}" title="${escAttr(def.desc || niceTitle)}">${escAttr(uMeta.badge)}</span>`
      + (isBp ? `<span class="step-status-pill bp" data-pill="bp" title="Breakpoint aktif — klik untuk mematikan">&#9679; BP</span>` : "")
      + (isMuted ? `<span class="step-status-pill off" data-pill="off" title="Langkah sedang dinonaktifkan sementara — klik untuk mengaktifkan">OFF</span>` : "")
      + (isBpHit ? '<span class="badge warn" style="font-size:10px;padding:1px 6px;">&#9654; STOP BP</span>' : "")
      + `<span class="collapse-summary" style="display:inline-block;" title="${escAttr(uMeta.summary)}">${escAttr(uMeta.summary)}</span>`
      + featPillsHTML
    );
    const bpPill = left.querySelector('[data-pill="bp"]');
    if (bpPill) bpPill.onclick = (ev) => { ev.stopPropagation(); pushUndoSnapshot(); s.breakpoint = false; renderEditor(); onAfterStepChange(); };
    const offPill = left.querySelector('[data-pill="off"]');
    if (offPill) offPill.onclick = (ev) => { ev.stopPropagation(); pushUndoSnapshot(); s.disabled = false; renderEditor(); onAfterStepChange(); };

    card.addEventListener("mouseenter", () => previewStepOnScreen(s));
    card.addEventListener("mouseleave", () => previewStepOnScreen(null));

    // v20.7 Clean Card Header (Select [left] | Play | Duplicate | Disable/Enable | Delete | More ⋯ | Collapse)
    const canInspect = INSPECTABLE_TYPES.has(s.type);
    const acts = document.createElement("div"); acts.className = "step-actions";
    acts.innerHTML = `
      <button class="btn btn-sm btn-primary step-icon-btn" data-act="play" title="Jalankan langkah ini langsung di Designer &amp; perbarui layar 5250">&#9654;</button>
      <button class="btn btn-sm step-icon-btn" data-act="dup" title="Gandakan kartu langkah ini tepat di bawahnya (1-klik)"><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path></svg></button>
      <button class="btn btn-sm step-icon-btn${isMuted ? " is-off" : ""}" data-act="toggle-en" title="${isMuted ? "Aktifkan kembali langkah ini (1-klik)" : "Nonaktifkan sementara / lewati langkah ini saat jalan (1-klik)"}"><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M18.36 6.64a9 9 0 1 1-12.73 0"></path><line x1="12" y1="2" x2="12" y2="12"></line></svg></button>
      <button class="btn btn-sm step-icon-btn del-quick" data-act="del" title="Hapus langkah ini langsung (1-klik, bisa Ctrl+Z)">&#10005;</button>
      <div class="step-menu-wrap">
        <button class="btn btn-sm step-icon-btn" data-act="menu" title="Menu aksi lanjutan (Inspect Match, Run From Here, Copy, Guard, Breakpoint, Move to #)">&#8943;</button>
        <div class="step-popover" data-pop="1">
          ${canInspect ? `<button class="step-pop-item" data-act="inspect" title="Cek kecocokan target pada layar Screen Picker saat ini &amp; lihat isi fieldnya"><span>&#128269; Inspect Match</span></button>` : ""}
          <button class="step-pop-item" data-act="run-from" title="Jalankan dari langkah #${idx + 1} sampai akhir blok ini secara berurutan"><span>&#9193; Run From Here</span></button>
          <button class="step-pop-item" data-act="guard" title="Sisipkan blok IF penjagaan ([FILL_OK]/[WAIT_OK]/[READ_OK]) tepat di bawah kartu ini"><span>&#128737; ${hasGuardBelow ? "Add Another Guard" : "Add Guard (IF)"}</span></button>
          <div class="step-pop-sep"></div>
          <button class="step-pop-item" data-act="bp" title="Pasang atau matikan Breakpoint debug pada langkah ini"><span>&#9679; ${isBp ? "Remove Breakpoint" : "Set Breakpoint"}</span></button>
          <button class="step-pop-item" data-act="copy" title="Salin langkah ini ke clipboard agar bisa ditempel di section lain"><span>&#128203; Copy Step</span></button>
          <button class="step-pop-item" data-act="move-num" title="Pindahkan kartu ini ke nomor urut tertentu tanpa drag"><span>&#8645; Move to #...</span></button>
        </div>
      </div>
      <button class="btn btn-sm step-icon-btn" data-act="col" title="Lipat atau buka detail kartu langkah">${isCollapsed ? "&#9656;" : "&#9662;"}</button>`;

    const pop = acts.querySelector('[data-pop="1"]');
    acts.querySelector('[data-act="play"]').onclick = (ev) => { ev.stopPropagation(); closeAllStepPopovers(); playStepInDesigner(s, def.label); };
    acts.querySelector('[data-act="toggle-en"]').onclick = (ev) => { ev.stopPropagation(); closeAllStepPopovers(); pushUndoSnapshot(); s.disabled = !s.disabled; renderEditor(); onAfterStepChange(); };
    acts.querySelector('[data-act="del"]').onclick = (ev) => { ev.stopPropagation(); closeAllStepPopovers(); pushUndoSnapshot(); selectedStepRefs.delete(s); list.splice(idx, 1); renderEditor(); onAfterStepChange(); };
    acts.querySelector('[data-act="menu"]').onclick = (ev) => {
      ev.stopPropagation();
      const willOpen = !pop.classList.contains("open");
      closeAllStepPopovers();
      if (willOpen) pop.classList.add("open");
    };
    acts.querySelector('[data-act="col"]').onclick = (ev) => { ev.stopPropagation(); s._collapsed = !s._collapsed; renderEditor(); };
    acts.querySelector('[data-act="dup"]').onclick = (ev) => { ev.stopPropagation(); closeAllStepPopovers(); pushUndoSnapshot(); list.splice(idx + 1, 0, JSON.parse(JSON.stringify(s))); renderEditor(); onAfterStepChange(); };
    if (canInspect) {
      acts.querySelector('[data-act="inspect"]').onclick = (ev) => { ev.stopPropagation(); closeAllStepPopovers(); inspectStepMatchOnScreen(s); };
    }
    acts.querySelector('[data-act="run-from"]').onclick = (ev) => {
      ev.stopPropagation(); closeAllStepPopovers();
      const slice = list.slice(idx).filter(x => !x.disabled);
      runStepsInDesigner(slice, `FROM_#${idx + 1}`);
    };
    acts.querySelector('[data-act="guard"]').onclick = (ev) => { ev.stopPropagation(); closeAllStepPopovers(); insertAutoGuardBelow(list, idx, s); };
    acts.querySelector('[data-act="bp"]').onclick = (ev) => { ev.stopPropagation(); closeAllStepPopovers(); pushUndoSnapshot(); s.breakpoint = !s.breakpoint; renderEditor(); onAfterStepChange(); };
    acts.querySelector('[data-act="copy"]').onclick = (ev) => {
      ev.stopPropagation(); closeAllStepPopovers();
      stepClipboard = [JSON.parse(JSON.stringify(s))];
      syncBulkBar();
      toast(`1 langkah (${niceTitle}) disalin ke clipboard — klik Paste di section mana saja.`);
    };
    acts.querySelector('[data-act="move-num"]').onclick = (ev) => {
      ev.stopPropagation(); closeAllStepPopovers();
      const ans = prompt(`Pindahkan kartu #${idx + 1} (${niceTitle}) ke nomor urut (1–${list.length}):`, String(idx + 1));
      if (ans === null) return;
      const tNum = parseInt(ans, 10);
      if (isNaN(tNum) || tNum < 1 || tNum > list.length) { toast(`Masukkan nomor urut antara 1 dan ${list.length}.`, true); return; }
      reorderStepToNumber(list, idx, tNum);
    };

    head.addEventListener("dblclick", (ev) => {
      if (["INPUT", "BUTTON", "SELECT"].includes(ev.target.tagName) || ev.target.closest(".step-num-pill") || ev.target.closest(".step-menu-wrap")) return;
      s._collapsed = !s._collapsed; renderEditor();
    });
    head.appendChild(left); head.appendChild(acts);
    card.appendChild(head);

    const body = document.createElement("div"); body.className = "step-body";
    const mk = (lbl, key, ph = "", wStyle = "", tip = "") => {
      const tAttr = tip ? ` title="${escAttr(tip)}"` : "";
      return `<div><label${tAttr}>${lbl}</label><input type="text" data-k="${key}" style="${wStyle}" value="${escAttr(s[key])}" placeholder="${escAttr(ph)}"${tAttr}></div>`;
    };

    const renderAutoMarkRowHTML = (st, allowRowTarget = false) => {
      const mkMode = String(st.mark || "off").toLowerCase();
      const mkStyle = String(st.mark_style || "fill").toLowerCase();
      const mkTarget = String(st.mark_target || "field").toLowerCase();
      const isAfter = mkMode === "after";
      const isBA = mkMode === "before_after";
      const isActive = isAfter || isBA;
      const curMarkLbl = ("mark_label" in st && st.mark_label !== undefined) ? String(st.mark_label) : "after";
      const curLblBef = ("label_before" in st && st.label_before !== undefined) ? String(st.label_before) : "before";
      const curLblAft = ("label_after" in st && st.label_after !== undefined) ? String(st.label_after) : "after";
      return `<div class="mt-6" style="padding:7px 9px;border-radius:6px;background:var(--panel);border:1px solid var(--border-soft);">
        <div class="${isActive ? (allowRowTarget ? "grid-3" : "grid-2") : "grid-2"}" style="align-items:end;">
          <div>
            <label title="Opsional: Off = normal | After Only = pasang kotak merah setelah isi (ikut terpotret di snap: berikutnya) | Before &amp; After = otomatis Mark+Snap sebelum isi ([LAST_BEFORE_IMG]) dan sesudah isi ([LAST_AFTER_IMG])">Auto-Mark</label>
            <select data-k="mark" title="Mode Auto-Mark opsional pada field ini">
              <option value="off" ${!isActive ? "selected" : ""}>Off</option>
              <option value="after" ${isAfter ? "selected" : ""}>After Only (Mark Field)</option>
              <option value="before_after" ${isBA ? "selected" : ""}>Before &amp; After (Auto Snap)</option>
            </select>
          </div>
          ${isActive ? `<div>
            <label title="Gaya penandaan merah di screenshot">Mark Style</label>
            <select data-k="mark_style" title="Pilih gaya kotak merah">
              <option value="fill" ${mkStyle === "fill" ? "selected" : ""}>Red Fill + Box</option>
              <option value="box" ${mkStyle === "box" ? "selected" : ""}>Red Box</option>
              <option value="underline" ${mkStyle === "underline" ? "selected" : ""}>Red Underline</option>
            </select>
          </div>` : `<div></div>`}
          ${(isActive && allowRowTarget) ? `<div>
            <label title="Field Input = tandai kotak input yang diisi saja (default) | Full Row = tandai 1 baris subfile penuh">Mark Target</label>
            <select data-k="mark_target" title="Area yang diberi tanda merah">
              <option value="field" ${mkTarget !== "row" ? "selected" : ""}>Field Input</option>
              <option value="row" ${mkTarget === "row" ? "selected" : ""}>Full Row</option>
            </select>
          </div>` : ""}
        </div>
        ${isAfter ? `<div class="mt-6">
          <div><label title="Tulisan label di atas kotak merah (default: after; bisa ganti teks/[VAR] atau kosongkan jika tanpa tulisan)">Mark Label</label><input type="text" data-k="mark_label" value="${escAttr(curMarkLbl)}" placeholder="after (empty = no label)" title="Tulisan label marking (kosongkan jika tidak ingin badge teks)"></div>
        </div>` : ""}
        ${isBA ? `<div class="grid-2 mt-6">
          <div><label title="Tulisan label marking pada foto SEBELUM isi (default: before; bisa ganti teks/[VAR] atau kosongkan)">Label Before</label><input type="text" data-k="label_before" value="${escAttr(curLblBef)}" placeholder="before (empty = no label)" title="Tulisan label foto Before"></div>
          <div><label title="Tulisan label marking pada foto SESUDAH isi (default: after; bisa ganti teks/[VAR] atau kosongkan)">Label After</label><input type="text" data-k="label_after" value="${escAttr(curLblAft)}" placeholder="after (empty = no label)" title="Tulisan label foto After"></div>
        </div>
        <div class="grid-2 mt-6">
          ${mk("Excel Col Before (opt)", "save_before", "e.g. before (empty = PNG only)", "", "Opsional: langsung simpan screenshot Before ke kolom Excel ini (kosong = simpan PNG ke folder captures saja & isi [LAST_BEFORE_IMG])")}
          ${mk("Excel Col After (opt)", "save_after", "e.g. after (empty = PNG only)", "", "Opsional: langsung simpan screenshot After ke kolom Excel ini (kosong = simpan PNG ke folder captures saja & isi [LAST_AFTER_IMG])")}
        </div>` : ""}
      </div>`;
    };

    const renderThenPressSelectHTML = (curVal) => {
      const cv = String(curVal || "").toUpperCase();
      return `<select data-k="then_press" title="Opsional: langsung tekan tombol ini setelah kursor mendarat (mis. F1 di Joblog atau F4 untuk prompt)">
        <option value="" ${!cv ? "selected" : ""}>None (Cursor Only)</option>
        ${PCOMM_KEYS.map(k => `<option value="${k}" ${cv === k ? "selected" : ""}>${k}</option>`).join("")}
      </select>`;
    };
    const renderCleanSelectHTML = (curVal) => {
      const cv = String(curVal || "").toLowerCase();
      return `<select data-k="clean" title="Opsional: bersihkan teks hasil bacaan secara otomatis sebelum disimpan ke [VAR]">
        <option value="" ${!cv ? "selected" : ""}>None (Raw Trim)</option>
        <option value="trim" ${cv === "trim" ? "selected" : ""}>Trim Extra Spaces</option>
        <option value="num" ${cv === "num" ? "selected" : ""}>Clean Number (1,500.00 → 1500.00)</option>
        <option value="digits" ${cv === "digits" ? "selected" : ""}>Digits Only (0–9)</option>
        <option value="upper" ${cv === "upper" ? "selected" : ""}>UPPERCASE</option>
        <option value="lower" ${cv === "lower" ? "selected" : ""}>lowercase</option>
      </select>`;
    };

    if (s.type === "fill") {
      const hasSlots = Array.isArray(s.slots) && s.slots.length > 0;
      const advFillOpen = !!(s.rows || s.spec || (s.occurrence && s.occurrence !== "1") || (s.mark && s.mark !== "off") || s.field_exit === "yes" || s.erase === "no");
      if (hasSlots) {
        body.innerHTML = `<div class="row" style="justify-content:space-between;align-items:flex-end;gap:8px;flex-wrap:wrap;">
          <div style="flex:2;min-width:160px;">${mk("Screen Label", "label", "e.g. Account", "", "Teks label acuan di layar 5250 yang dipakai mencari kotak input di dekatnya")}</div>
          <div style="width:96px;">${mk("Row Range", "rows", "e.g. 8-18", "", "Filter baris pencarian label (opsional, mis. 8-18 atau 12; kosong = semua baris)")}</div>
          <div style="width:148px;"><label title="Urutan kemunculan jika label muncul lebih dari 1x di layar">Match #</label>${renderOccPickerHTML(s, true)}</div>
          <button class="btn btn-sm" data-act="single-fill" style="margin-bottom:2px;" title="Ubah dari mode multi-slot menjadi 1 field sederhana">Single Field</button>
        </div>
        ${renderAutoMarkRowHTML(s, false)}`;
      } else {
        body.innerHTML = `<div class="grid-2">${mk("Screen Label", "label", "e.g. User or Selection", "", "Teks label di layar AS/400 (kolom 1-80) sebagai patokan lokasi kotak input")}${mk("Value / Variable", "value", "e.g. [ACCOUNT_NO] or 0010", "", "Nilai teks atau variabel [KOLOM_EXCEL] yang akan diketik ke field")}</div>
          <details class="step-adv-box"${advFillOpen ? " open" : ""}>
            <summary><span>&#9881; Advanced Options (Direction, Input Mode, Row Filter, Auto-Mark)</span><span style="font-size:10px;opacity:.75;">${advFillOpen ? "Active" : "Default"}</span></summary>
            <div class="step-adv-body">
              <div class="grid-4">
                <div><label title="Posisi kotak input terhadap label pada baris yang sama (Right = kanan, Left = kiri, Below = baris bawah)">Direction</label><select data-k="dir" title="Posisi kotak input terhadap label"><option value="right" ${(s.dir || "right") === "right" ? "selected" : ""}>Right</option><option value="left" ${s.dir === "left" ? "selected" : ""}>Left</option><option value="below" ${s.dir === "below" ? "selected" : ""}>Below</option></select></div>
                ${mk("Field #", "slot", "1", "", "Nomor urut kotak input di arah yang dipilih (1 = kotak terdekat dari label)")}${mk("Format Guard", "spec", "ALPHA(10)", "", "Opsional: validasi tipe & panjang field otomatis dari layar 5250 (mis. ALPHA(10) / NUM(6))")}
                <div><label title="Atur perlakuan terhadap karakter lama di sebelah kanan kursor (hapus kanan / Field Exit / timpa huruf depan saja)">Input Mode</label>${renderFillClearSelectHTML(s)}</div>
              </div>
              <div class="grid-2 mt-6">
                ${mk("Row Range (optional)", "rows", "Empty = all rows (e.g. 8-18)", "", "Opsional: batasi pencarian label hanya pada baris tertentu, mis. 8-18 atau 10")}
                <div><label title="Urutan kemunculan jika teks label yang sama muncul lebih dari 1 kali di layar">Match #</label>${renderOccPickerHTML(s)}</div>
              </div>
              ${renderAutoMarkRowHTML(s, false)}
            </div>
          </details>`;
      }
    }
    else if (s.type === "fill_row") {
      const scMode = String(s.scroll || "off").toLowerCase();
      const scOn = scMode !== "off" && scMode !== "";
      const isRightDir = String(s.dir || "left").toLowerCase() === "right";
      const isExact = String(s.exact || "no").toLowerCase() === "yes";
      const curKeyDown = String(s.key_down || "PAGEDOWN").toUpperCase();
      const curKeyUp = String(s.key_up || "PAGEUP").toUpperCase();
      const skMode = String(s.scroll_keys || "").toLowerCase() === "custom"
        || (String(s.scroll_keys || "").toLowerCase() !== "default" && ((s.key_down && curKeyDown !== "PAGEDOWN") || (s.key_up && curKeyUp !== "PAGEUP")))
        ? "custom" : "default";
      const needDownKey = scMode === "auto" || scMode === "down" || scMode === "top_down";
      const needUpKey = scMode === "auto" || scMode === "up" || scMode === "top_down";
      const asMode = String(s.after_scroll || "").toLowerCase() === "sub"
        || (String(s.after_scroll || "").toLowerCase() !== "off" && String(s.scroll_sub || "").trim() !== "")
        ? "sub" : "off";
      const subNames = Object.keys(cfgObj?.subs || {});
      const curScrollSub = String(s.scroll_sub || "").trim();
      const missingScrollSub = curScrollSub && !subNames.includes(curScrollSub);
      const mkKeyOpts = (curK) => PCOMM_KEYS.map(k => `<option value="${k}" ${curK === k ? "selected" : ""}>${k}</option>`).join("");
      body.innerHTML = `<div class="grid-2">${mk("Row Match Text", "match", "e.g. [NO_CIF] [VALUTA] or ACC001 USD", "", "1 bentang teks (bisa 1 atau 2+ kolom sejajar di baris yang sama; spasi fleksibel otomatis cocok meski jarak spasi berubah)")}${mk("Value / Variable", "value", "e.g. X, [RATE] (empty = focus only)", "", "Nilai teks atau variabel yang diketik ke kotak input pada baris yang cocok (kosong = hanya berhenti & fokus kursor di baris itu)")}</div>
      <div class="grid-4 mt-8">
        <div><label title="Posisi kotak input terhadap teks pencocok pada baris yang sama">Direction</label><select data-k="dir" title="Posisi kotak input pada baris yang sama"><option value="left" ${!isRightDir ? "selected" : ""}>Left</option><option value="right" ${isRightDir ? "selected" : ""}>Right</option></select></div>
        ${isRightDir ? mk("Slot #", "slot", "1", "", "Nomor urut kotak input di kanan teks (1 = kotak pertama, 2 = kotak kedua, dst.)") : mk("Column (optional)", "col", "5", "", "Opsional: isi langsung kolom tertentu pada baris cocok tanpa cari kotak otomatis")}
        ${mk("Subfile Rows", "rows", "e.g. 6-18", "", "Rentang baris subfile/tabel yang dipindai & dipantau saat Auto-Scroll (mis. 6-18; kosong = otomatis kecualikan header 1-3 & footer 22-24)")}
        <div><label title="Atur perlakuan terhadap karakter lama di sebelah kanan kursor (hapus kanan / Field Exit / timpa huruf depan saja)">Input Mode</label>${renderFillClearSelectHTML(s)}</div>
      </div>
      <div class="mt-6" style="padding:7px 9px;border-radius:6px;background:var(--panel);border:1px solid var(--border-soft);">
        <div class="grid-3" style="align-items:end;">
          <div>
            <label title="Auto-Scroll Subfile: Off = layar aktif saja | Auto = cek layar ini -> turun sampai mentok -> balik naik sampai mentok atas | Down / Up / Top -> Down">Subfile Scroll</label>
            <select data-k="scroll" title="Mode pencarian lintas halaman subfile/menu otomatis">
              <option value="off" ${!scOn ? "selected" : ""}>Off (Current Page)</option>
              <option value="auto" ${scMode === "auto" ? "selected" : ""}>Auto (Down &rarr; Up)</option>
              <option value="down" ${scMode === "down" ? "selected" : ""}>Down Only</option>
              <option value="up" ${scMode === "up" ? "selected" : ""}>Up Only</option>
              <option value="top_down" ${scMode === "top_down" ? "selected" : ""}>Top &rarr; Down</option>
            </select>
          </div>
          <div>
            <label title="Yes = hanya cocok kata/kolom utuh (contoh: '10' tidak nyasar ke '105')">Exact Match</label>
            <select data-k="exact" title="Cegah salah cocok substring mirip seperti 10 -> 105">
              <option value="no" ${!isExact ? "selected" : ""}>No (Flexible)</option>
              <option value="yes" ${isExact ? "selected" : ""}>Yes (Whole Token)</option>
            </select>
          </div>
          ${isRightDir ? mk("Column (optional)", "col", "Optional override", "", "Opsional: paksa kolom tetap pada baris yang ketemu") : `<div></div>`}
        </div>
        ${scOn ? `<div class="${(needDownKey && needUpKey) ? "grid-4" : "grid-3"} mt-6" style="align-items:end;">
          <div>
            <label title="Default = PageDown / PageUp standar subfile | Custom Keys = pilih tombol sendiri (mis. F8/F7, ENTER, F19/F20)">Scroll Keys</label>
            <select data-k="scroll_keys" title="Pilih tombol default PageDown/PageUp atau mode Custom Keys">
              <option value="default" ${skMode !== "custom" ? "selected" : ""}>Default (PageDown / PageUp)</option>
              <option value="custom" ${skMode === "custom" ? "selected" : ""}>Custom Keys</option>
            </select>
          </div>
          ${mk("Max Pages", "max_pages", "50", "", "Batas maksimal halaman scroll per arah agar anti infinite loop (default 50)")}
          ${needDownKey ? mk("Bottom Text (opt)", "end", "Bottom", "", "Kata/kalimat penanda batas BAWAH halaman (default Bottom; deteksi layar tidak berubah & auto-RESET tetap aktif otomatis)") : ""}
          ${needUpKey ? mk("Top Text (opt)", "top", "e.g. Top, Page 1", "", "Kata/kalimat penanda batas ATAS / awal halaman (opsional, mis. Top / Page 1) agar Auto-Scroll berhenti naik") : ""}
        </div>` : ""}
        ${(scOn && skMode === "custom") ? `<div class="${(needDownKey && needUpKey) ? "grid-2" : "grid-1"} mt-6">
          ${needDownKey ? `<div><label title="Tombol AS/400 untuk lanjut / turun halaman berikutnya (mis. PAGEDOWN, F8, ENTER, F20)">Next / Down Key</label><select data-k="key_down" title="Tombol untuk halaman berikutnya / turun">${mkKeyOpts(curKeyDown)}</select></div>` : ""}
          ${needUpKey ? `<div><label title="Tombol AS/400 untuk kembali / naik halaman sebelumnya (mis. PAGEUP, F7, F19)">Prev / Up Key</label><select data-k="key_up" title="Tombol untuk halaman sebelumnya / naik">${mkKeyOpts(curKeyUp)}</select></div>` : ""}
        </div>` : ""}
        ${scOn ? `<div class="grid-2 mt-6" style="align-items:end;">
          <div>
            <label title="Jalankan Subflow [SUB] secara otomatis setelah setiap aksi tombol scroll (untuk tangani popup SPV / konfirmasi / reset menu). Gunakan break di dalam [SUB] untuk langsung hentikan Auto-Scroll, atau continue untuk lanjut ke baris Excel berikutnya.">After Scroll</label>
            <select data-k="after_scroll" title="Aksi opsional yang dijalankan setelah setiap perpindahan halaman scroll">
              <option value="off" ${asMode !== "sub" ? "selected" : ""}>Off</option>
              <option value="sub" ${asMode === "sub" ? "selected" : ""}>Run [SUB]</option>
            </select>
          </div>
          ${asMode === "sub" ? `<div>
            <label title="Pilih [SUB] penjaga scroll. Di dalam [SUB]: break = hentikan Auto-Scroll saja, continue = hentikan scroll & lanjut baris Excel berikutnya, stop = hentikan seluruh proses. Variabel [SCROLL_KEY] berisi tombol yang baru ditekan.">Subroutine ([SUB])</label>
            <select data-k="scroll_sub" class="${missingScrollSub ? "err-border" : ""}" title="Subflow [SUB] yang dipanggil setelah setiap 1x scroll">
              <option value="">Select Subflow...</option>
              ${subNames.map(sn => `<option value="${escAttr(sn)}" ${sn === curScrollSub ? "selected" : ""}>${escAttr(sn)}</option>`).join("")}
              ${missingScrollSub ? `<option value="${escAttr(curScrollSub)}" selected>${escAttr(curScrollSub)} (Not found)</option>` : ""}
            </select>
          </div>` : `<div></div>`}
        </div>` : ""}
      </div>
      ${renderAutoMarkRowHTML(s, true)}`;
    }
    else if (s.type === "read_near") {
      const advReadOpen = !!(s.rows || (s.occurrence && s.occurrence !== "1") || s.clean);
      body.innerHTML = `<div class="grid-2">${mk("Target Variable", "var", "e.g. VNAME", "", "Nama variabel tujuan untuk menyimpan teks hasil bacaan (dipakai sebagai [VNAMA])")}${mk("Screen Label", "label", "e.g. Job Status", "", "Teks label di layar AS/400 sebagai acuan posisi pembacaan")}</div>
      <div class="grid-3 mt-8">
        <div><label title="Posisi teks/field yang dibaca relatif terhadap label">Direction</label><select data-k="dir" title="Arah posisi teks terhadap label"><option value="right" ${(s.dir || "right") === "right" ? "selected" : ""}>Right</option><option value="left" ${s.dir === "left" ? "selected" : ""}>Left</option><option value="below" ${s.dir === "below" ? "selected" : ""}>Below</option></select></div>
        ${mk("Field #", "slot", "1", "", "Nomor urut kotak/teks di arah yang dipilih (1 = terdekat)")}${mk("Max Length", "len", "20", "", "Panjang maksimal karakter yang dibaca jika bukan field input")}
      </div>
      <details class="step-adv-box"${advReadOpen ? " open" : ""}>
        <summary><span>&#9881; Advanced Options (Clean/Format, Row Range, Match #)</span><span style="font-size:10px;opacity:.75;">${advReadOpen ? "Active" : "Default"}</span></summary>
        <div class="step-adv-body">
          <div class="grid-3">
            <div><label>Clean / Format Result</label>${renderCleanSelectHTML(s.clean)}</div>
            ${mk("Row Range (opt)", "rows", "e.g. 6-18", "", "Opsional: batasi pencarian label pada baris tertentu")}
            <div><label title="Urutan kemunculan jika teks label muncul lebih dari 1 kali di layar">Match #</label>${renderOccPickerHTML(s)}</div>
          </div>
        </div>
      </details>`;
    }
    else if (s.type === "fill_at") body.innerHTML = `<div class="grid-4">${mk("Row (1-24 / [VAR])", "row", "10 / [CURSOR_ROW]", "", "Nomor baris 1-24 atau variabel dinamis seperti [CURSOR_ROW] / [CURSOR_ROW]+1")}${mk("Start Column (1-80 / [VAR])", "col", "5 / [CURSOR_COL]", "", "Kolom awal 1-80 atau variabel dinamis seperti [CURSOR_COL]+4")}${mk("Value / Variable", "value", "e.g. X or [CODE]", "", "Nilai teks atau variabel yang diketik ke koordinat tersebut")}<div><label title="Atur perlakuan terhadap karakter lama di sebelah kanan kursor (hapus kanan / Field Exit / timpa huruf depan saja)">Input Mode</label>${renderFillClearSelectHTML(s)}</div></div>${renderAutoMarkRowHTML(s, false)}`;
    else if (s.type === "focus") {
      const advFocOpen = !!(s.rows || (s.occurrence && s.occurrence !== "1") || s.then_press);
      body.innerHTML = `<div class="grid-3">${mk("Screen Label", "label", "e.g. Default branch", "", "Teks label di layar untuk menempatkan kursor di field dekatnya tanpa menghapus isi") }<div><label title="Arah kotak input terhadap label">Direction</label><select data-k="dir" title="Arah kotak input"><option value="right" ${(s.dir || "right") === "right" ? "selected" : ""}>Right</option><option value="left" ${s.dir === "left" ? "selected" : ""}>Left</option><option value="below" ${s.dir === "below" ? "selected" : ""}>Below</option></select></div>${mk("Field #", "slot", "1", "", "Nomor urut field di arah tersebut (1 = terdekat)")}</div>
      <details class="step-adv-box"${advFocOpen ? " open" : ""}>
        <summary><span>&#9881; Advanced Options (Then Press Key, Row Range, Match #)</span><span style="font-size:10px;opacity:.75;">${advFocOpen ? "Active" : "Default"}</span></summary>
        <div class="step-adv-body"><div class="grid-3">
          <div><label>Then Press Key (opt)</label>${renderThenPressSelectHTML(s.then_press)}</div>
          ${mk("Row Range (opt)", "rows", "e.g. 6-18", "", "Opsional: batasi baris pencarian label")}
          <div><label title="Urutan kemunculan jika teks label muncul lebih dari 1 kali di layar">Match #</label>${renderOccPickerHTML(s)}</div>
        </div></div>
      </details>`;
    }
    else if (s.type === "cursor_at") body.innerHTML = `<div class="grid-3">${mk("Target Row (1-24 / [VAR])", "row", "e.g. 12", "", "Baris tujuan kursor (1-24) atau variabel seperti [CURSOR_ROW]")}${mk("Target Column (1-80 / [VAR])", "col", "e.g. 5", "", "Kolom tujuan kursor (1-80) atau variabel seperti [CURSOR_COL]")}<div><label>Then Press Key (opt)</label>${renderThenPressSelectHTML(s.then_press)}</div></div>`;
    else if (s.type === "cursor_text") {
      const advCtOpen = !!(s.offset_col && s.offset_col !== "0" || s.case === "yes" || s.then_press || (s.occurrence && s.occurrence !== "1"));
      body.innerHTML = `<div class="grid-2">${mk("Target Text (separate multiple with |)", "text", "e.g. CPF|MCH or [ERR_CODE]", "", "Teks yang dicari di layar (pisahkan dengan | untuk multi-target)")}${mk("Row Range (optional)", "rows", "e.g. 4-20", "", "Opsional: batasi rentang baris pencarian (kosong = semua baris)")}</div>
      <details class="step-adv-box"${advCtOpen ? " open" : ""}>
        <summary><span>&#9881; Advanced Options (Then Press Key, Match #, Offset, Case)</span><span style="font-size:10px;opacity:.75;">${advCtOpen ? "Active" : "Default"}</span></summary>
        <div class="step-adv-body"><div class="grid-4">
          <div><label>Then Press Key (opt)</label>${renderThenPressSelectHTML(s.then_press)}</div>
          <div><label title="Urutan kemunculan jika teks muncul lebih dari 1 kali di layar">Match #</label>${renderOccPickerHTML(s)}</div>
          ${mk("Column Offset", "offset_col", "0 (+2 / -2)", "", "Geser kolom kursor relatif dari awal teks cocok (mis. +2 atau -2)")}
          <div><label title="Apakah pencarian membedakan huruf besar/kecil">Case Sensitive</label><select data-k="case" title="No = abaikan huruf besar/kecil | Yes = harus persis"><option value="no" ${(s.case || "no") !== "yes" ? "selected" : ""}>No</option><option value="yes" ${s.case === "yes" ? "selected" : ""}>Yes</option></select></div>
        </div></div>
      </details>`;
    }
    else if (s.type === "type") body.innerHTML = mk("Text to Type at Cursor", "value", "e.g. W or [CHOICE]");
    else if (s.type === "type_at") body.innerHTML = `<div class="grid-3">${mk("Row (1-24 / [VAR])", "row", "1 / [CURSOR_ROW]")}${mk("Column (1-80 / [VAR])", "col", "1 / [CURSOR_COL]")}${mk("Text", "value", "")}</div>`;
    else if (s.type === "press") {
      const repVal = parseInt(String(s.repeat || "1"), 10);
      const advPressOpen = ((!isNaN(repVal) && repVal > 1) || !!String(s.wait || "").trim());
      body.innerHTML = `<div><label>AS/400 Function / Keyboard Key</label><select data-k="key" title="Tombol fungsi atau keyboard AS/400 yang dikirim ke sesi PC5250">${PCOMM_KEYS.map(k => `<option ${s.key === k ? "selected" : ""}>${k}</option>`).join("")}</select></div>
      <details class="step-adv-box"${advPressOpen ? " open" : ""}>
        <summary><span>&#9881; Advanced Options (Repeat ×N, Wait Text After)</span><span style="font-size:10px;opacity:.75;">${advPressOpen ? "Active" : "Default"}</span></summary>
        <div class="step-adv-body"><div class="grid-3">
          <div><label title="Jumlah pengulangan tekan tombol (1–50, mis. F3 sebanyak 3x)">Repeat Count (1–50)</label><input type="number" min="1" max="50" data-k="repeat" value="${escAttr(s.repeat || "1")}" placeholder="1"></div>
          ${mk("Wait Text After (opt)", "wait", "e.g. Main Menu|Selection", "", "Opsional: setelah tombol ditekan, otomatis tunggu teks ini muncul di layar")}
          ${mk("Wait Timeout (opt)", "timeout", "10s", "", "Batas waktu tunggu teks setelah tombol ditekan (default 10s)")}
        </div></div>
      </details>`;
    }
    else if (s.type === "read") {
      const advRdOpen = !!s.clean;
      body.innerHTML = `<div class="grid-2">${mk("Target Variable", "var", "e.g. VBARIS / VKSM")}<div class="grid-3">${mk("Row (1-24 / [VAR])", "row", "[CURSOR_ROW]")}${mk("Col (1-80 / [VAR])", "col", "1")}${mk("Length", "len", "80")}</div></div>
      <details class="step-adv-box"${advRdOpen ? " open" : ""}>
        <summary><span>&#9881; Advanced Options (Clean / Format Result)</span><span style="font-size:10px;opacity:.75;">${advRdOpen ? "Active" : "Default"}</span></summary>
        <div class="step-adv-body"><div><label>Clean / Format Result</label>${renderCleanSelectHTML(s.clean)}</div></div>
      </details>`;
    }
    else if (s.type === "read_subfile") body.innerHTML = `<div class="grid-2">${mk("Subfile Rows (start-end)", "rows", "8-18")}${mk("Output Sheet Name", "out_sheet", "Subfile_Data")}</div><div class="mt-8">${mk("Columns (NAME=start-end | ...)", "cols", "ACC=5-18 | NAME=20-45")}</div><div class="grid-3 mt-8">${mk("End Marker Text", "end_text", "Bottom")}${mk("Max Pages", "max_pages", "50")}${mk("Reference Tag (optional)", "tag", "CIF=[CIF]")}</div>`;
    else if (s.type === "wait_text") body.innerHTML = `<div class="grid-2">${mk(String(s.mode || "").toLowerCase() === "disappear" ? "Wait Until Text Disappears (separate with |)" : "Target Text (separate multiple with |)", "text", String(s.mode || "").toLowerCase() === "disappear" ? "e.g. Processing...|Please Wait" : "e.g. Selection|===>")}${renderDurationPickerHTML("timeout", s.timeout || "10s", { label: "Timeout", defNum: 10, defUnit: "s", units: ["ms", "s", "m", "h"], presets: [{ lbl: "5s", val: "5s" }, { lbl: "10s", val: "10s" }, { lbl: "30s", val: "30s" }, { lbl: "1m", val: "1m" }] })}</div>`;
    else if (s.type === "wait_ready") body.innerHTML = renderDurationPickerHTML("timeout", /^\d+$/.test(String(s.timeout || "").trim()) ? (String(s.timeout).trim() + "ms") : (s.timeout || "15s"), { label: "OIA Timeout", defNum: 15, defUnit: "s", units: ["ms", "s", "m"], presets: [{ lbl: "5s", val: "5s" }, { lbl: "15s", val: "15s" }, { lbl: "30s", val: "30s" }, { lbl: "1m", val: "1m" }] });
    else if (s.type === "sleep") body.innerHTML = renderDurationPickerHTML("sec", s.sec || "1s", { label: "Wait Duration", defNum: 1, defUnit: "s", units: ["ms", "s", "m"], presets: [{ lbl: "500ms", val: "500ms" }, { lbl: "1s", val: "1s" }, { lbl: "3s", val: "3s" }, { lbl: "5s", val: "5s" }] });
    else if (s.type === "use_auth") {
      let curAlias = String(s.alias || "").trim();
      if (authAliasList.length === 1 && (!curAlias || !authAliasList.includes(curAlias))) {
        s.alias = authAliasList[0];
        curAlias = s.alias;
        setTimeout(() => onAfterStepChange(false), 0);
      }
      const hasVault = authAliasList.length > 0;
      const isMissing = hasVault && !!curAlias && !authAliasList.includes(curAlias);
      const opts = hasVault
        ? (isMissing ? [curAlias, ...authAliasList] : [...authAliasList])
        : (curAlias ? [curAlias] : ["OPERATOR"]);
      if (!curAlias && opts.length) {
        s.alias = opts[0];
        curAlias = s.alias;
      }
      body.innerHTML = `<label>Credentials Profile (from auth.enc)</label><div class="row"><select data-k="alias" style="flex:1;" class="${isMissing ? "err-border" : ""}">${opts.map(a => `<option value="${escAttr(a)}" ${a === curAlias ? "selected" : ""}>${escAttr(a)}${isMissing && a === curAlias ? " (Not in auth.enc)" : ""}</option>`).join("")}</select><button class="btn btn-sm" data-act="refauth">Refresh</button></div>${isMissing ? `<div class="hint" style="color:var(--red);">Profil '${escAttr(curAlias)}' tidak ada di auth.enc — pilih profil yang tersedia (${authAliasList.map(escAttr).join(", ")}).</div>` : ""}`;
    }
    else if (s.type === "call") {
      const subNames = Object.keys(cfgObj?.subs || {});
      const curSub = activeSection.startsWith("sub:") ? activeSection.slice(4) : "";
      const missing = s.sub && !subNames.includes(s.sub);
      body.innerHTML = `<label>Target Subflow ([SUB])</label><div class="row">
        <select data-k="sub" style="flex:1;" class="${missing ? "err-border" : ""}">
          <option value="">Select Subflow...</option>
          ${subNames.map(sn => `<option value="${escAttr(sn)}" ${sn === s.sub ? "selected" : ""}>${escAttr(sn)}${sn === curSub ? " (self)" : ""}</option>`).join("")}
        </select>
        <button class="btn btn-sm btn-blue" data-act="open-sub" ${s.sub && !missing ? "" : "disabled"}>Open Subflow</button>
        <button class="btn btn-sm" data-act="new-sub">+ New Subflow</button>
      </div>${missing ? `<div class="hint" style="color:#f87171;">Subflow '${escAttr(s.sub)}' tidak ditemukan! Pilih subflow yang tersedia atau buat baru.</div>` : ""}`;
    }
    else if (s.type === "var") {
      const op = s.op || "pad0";
      let argInputs = "";
      if (op === "pad0") argInputs = `<div class="grid-2">${mk("Source Value / [VAR]", "arg1", "e.g. [BRANCH]")}${mk("Total Digit Width", "arg2", "e.g. 4")}</div>`;
      else if (op === "datefmt") argInputs = `<div class="grid-2">${mk("Source Date / [VAR]", "arg1", "e.g. [DATE]")}${mk("Format (DDMMYY/CYYMMDD/YYYYMMDD)", "arg2", "DDMMYY")}</div>`;
      else if (op === "clean_num") argInputs = `<div class="grid-2">${mk("Source Text / [VAR]", "arg1", "e.g. [AMOUNT]")}<div class="chk mt-12"><input type="checkbox" data-k="arg2" ${String(s.arg2).toLowerCase() === "true" ? "checked" : ""}> Allow Decimal (.)</div></div>`;
      else if (op === "substr") argInputs = `<div class="grid-3">${mk("Text / [VAR]", "arg1", "[TEXT]")}${mk("Start (1-based)", "arg2", "1")}${mk("Length (optional)", "arg3", "6")}</div>`;
      else if (["upper", "lower", "trim", "int", "float"].includes(op)) argInputs = mk("Source Value / [VAR]", "arg1", "e.g. [VKSM]");
      else argInputs = mk("Formula", "expr", "e.g. [VSEV] + 1 or [A] * 100");
      body.innerHTML = `<div class="grid-2">${mk("Target Variable", "var", "e.g. RESULT")}<div><label title="Jenis olahan variabel: Pad Zero (tambah 0 di depan), Format Date, Clean Num (bersihkan koma/Rp), Substring (potong teks), UPPER/lower/Trim, Int/Float, atau Formula bebas">Operation</label><select data-k="op" title="Pad Zero (pad0) | Format Date (datefmt) | Clean Num (clean_num) | Substring (substr) | UPPER | lower | Trim | Int | Float | Formula (rumus bebas)">
        <option value="pad0" ${op === "pad0" ? "selected" : ""}>Pad Zero</option>
        <option value="datefmt" ${op === "datefmt" ? "selected" : ""}>Format Date</option>
        <option value="clean_num" ${op === "clean_num" ? "selected" : ""}>Clean Num</option>
        <option value="substr" ${op === "substr" ? "selected" : ""}>Substring</option>
        <option value="upper" ${op === "upper" ? "selected" : ""}>UPPER</option>
        <option value="lower" ${op === "lower" ? "selected" : ""}>lower</option>
        <option value="trim" ${op === "trim" ? "selected" : ""}>Trim</option>
        <option value="int" ${op === "int" ? "selected" : ""}>Int</option>
        <option value="float" ${op === "float" ? "selected" : ""}>Float</option>
        <option value="expr" ${op === "expr" ? "selected" : ""}>Formula</option>
      </select></div></div><div class="mt-8">${argInputs}</div>`;
    }
    else if (s.type === "save" || s.type === "save_img") body.innerHTML = `<div class="grid-2">${mk("Output Column Name", "col", s.type === "save_img" ? "EVIDENCE" : "STATUS")}${mk(s.type === "save_img" ? "Image Path / [VAR]" : "Value / Variable", "value", s.type === "save_img" ? "[LAST_SNAP_IMG]" : "BERHASIL")}</div>`;
    else if (s.type === "mark") {
      const mm = String(s.mode || "field").toLowerCase();
      const st = String(s.style || "fill").toLowerCase();
      const topRow = `<div class="grid-3">
        <div><label title="Cara memilih target tanda merah: By Label (cari field dekat label), By Text (cari teks/[VAR]), By Coord (baris,kolom,panjang), atau Clear (bersihkan antrean mark)">Mark Mode</label>
          <select data-k="mode" title="By Label = tandai kotak input di dekat label | By Text = cari teks/[VAR] | By Coord = koordinat (Row, Col, Len) | Clear = hapus semua antrean mark">
            <option value="field" ${mm === "field" ? "selected" : ""}>By Label</option>
            <option value="text" ${mm === "text" ? "selected" : ""}>By Text</option>
            <option value="coord" ${mm === "coord" ? "selected" : ""}>By Coord</option>
            <option value="clear" ${mm === "clear" ? "selected" : ""}>Clear</option>
          </select>
        </div>
        <div><label title="Gaya visual tanda merah di PNG screenshot: Fill (blok merah), Box (kotak garis), Underline (garis bawah), Double Box, atau Arrow (panah + kotak)">Style</label>
          <select data-k="style" ${mm === "clear" ? "disabled" : ""} title="Fill = blok merah | Box = kotak garis | Underline = garis bawah | Double Box = kotak ganda | Arrow = panah + kotak">
            <option value="fill" ${st === "fill" ? "selected" : ""}>Fill</option>
            <option value="box" ${st === "box" ? "selected" : ""}>Box</option>
            <option value="underline" ${st === "underline" ? "selected" : ""}>Underline</option>
            <option value="double" ${st === "double" ? "selected" : ""}>Double Box</option>
            <option value="arrow" ${st === "arrow" ? "selected" : ""}>Arrow</option>
          </select>
        </div>
        ${mm === "clear" ? '<div class="hint" style="align-self:end;padding-bottom:6px;">Clears all marks queued above.</div>' : mk("Badge Label (optional)", "label", "e.g. ADDRESS / CIF")}
      </div>`;
      let detailRow = "";
      if (mm === "field") {
        const dm = String(s.dir || "right").toLowerCase();
        const sl = String(s.slot || "1").toLowerCase();
        detailRow = `<div class="grid-3 mt-8">
          ${mk("Label Text Near Input Field", "target", "e.g. Alamat 1 / Account")}
          <div><label title="Arah posisi field input terhadap label">Direction</label>
            <select data-k="dir" title="Right = kanan label | Left = kiri label | Below = baris bawah label">
              <option value="right" ${dm === "right" ? "selected" : ""}>Right</option>
              <option value="left" ${dm === "left" ? "selected" : ""}>Left</option>
              <option value="below" ${dm === "below" ? "selected" : ""}>Below</option>
            </select>
          </div>
          <div class="grid-2">
            <div><label title="Nomor urut slot field input di dekat label (All = tandai semua slot)">Slot</label>
              <select data-k="slot" title="#1/#2/#3 = slot tertentu | All = semua slot field">
                <option value="1" ${sl === "1" ? "selected" : ""}>#1</option>
                <option value="2" ${sl === "2" ? "selected" : ""}>#2</option>
                <option value="3" ${sl === "3" ? "selected" : ""}>#3</option>
                <option value="all" ${sl === "all" ? "selected" : ""}>All</option>
              </select>
            </div>
            ${mk("Color Hex", "color", "#FF1E1E")}
          </div>
        </div>
        <div class="grid-2 mt-6">
          ${mk("Row Filter (optional, e.g. 6-18)", "rows", "Empty = all rows")}
          ${mk("Occurrence (optional: 1 / 2 / last)", "occurrence", "1")}
        </div>`;
      } else if (mm === "text") {
        const oc = String(s.occurrence || "1").toLowerCase();
        const cs = String(s.case || "no").toLowerCase();
        detailRow = `<div class="grid-3 mt-8">
          ${mk("Search Text or [VAR]", "text", "e.g. [VKSM] or APPROVED")}
          ${mk("Row Range (optional)", "rows", "e.g. 4-20")}
          <div class="grid-2">
            <div><label title="Kemunculan teks yang ditandai: 1st = pertama, Last = terakhir, All = semua kemunculan">Match</label>
              <select data-k="occurrence" title="1st = kemunculan pertama | Last = terakhir | All = semua">
                <option value="1" ${oc === "1" ? "selected" : ""}>1st</option>
                <option value="last" ${oc === "last" ? "selected" : ""}>Last</option>
                <option value="all" ${oc === "all" ? "selected" : ""}>All</option>
              </select>
            </div>
            <div><label title="Ignore = abaikan besar/kecil huruf | Exact = harus sama persis">Case</label>
              <select data-k="case" title="Ignore = tidak peka kapital | Exact = peka kapital">
                <option value="no" ${cs !== "yes" ? "selected" : ""}>Ignore</option>
                <option value="yes" ${cs === "yes" ? "selected" : ""}>Exact</option>
              </select>
            </div>
          </div>
        </div>`;
      } else if (mm === "coord") {
        detailRow = `<div class="grid-4 mt-8">
          ${mk("Row (/ [VAR])", "row", "8 / [CURSOR_ROW]")}
          ${mk("End Row (opt)", "end_row", "")}
          ${mk("Column (/ [VAR])", "col", "1 / [CURSOR_COL]")}
          ${mk("Length", "len", "80")}
        </div>`;
      }
      body.innerHTML = topRow + detailRow;
    }
    else if (s.type === "snap" || s.type === "snap_err") body.innerHTML = `<div class="grid-2">
      <div><label title="Override mode screenshot khusus langkah ini (Default = ikut General Settings)">Screenshot Mode (optional)</label>
        <select data-k="mode" title="Default = ikut Settings | 5250 Color = warna 5250 lengkap aman saat minimized | Classic = hijau/merah ringan">
          <option value="" ${!s.mode ? "selected" : ""}>Default</option>
          <option value="render_color" ${s.mode === "render_color" ? "selected" : ""}>5250 Color</option>
          <option value="render" ${s.mode === "render" ? "selected" : ""}>Classic</option>
        </select>
      </div>
      ${mk("Auto Save to Excel Col (opt)", "save_col", "e.g. BUKTI (empty = PNG only)", "", "Opsional: langsung tempel gambar screenshot ke kolom Excel ini (otomatis masuk juga ke Generator Template Excel)")}
    </div>`;
    else if (s.type === "dump") {
      const isMulti = ["all", "multi", "multi-page", "multipage"].includes(String(s.pages || "").trim().toLowerCase());
      const sk = String(s.key || "PAGEDOWN").toUpperCase();
      const kh = String(s.keep_header || "yes").toLowerCase() !== "no" ? "yes" : "no";
      const dd = String(s.dedup || "yes").toLowerCase() !== "no" ? "yes" : "no";
      body.innerHTML = `<div class="grid-3">
        <div><label title="Single = tangkap 1 layar aktif saja | Multi-Page = otomatis gulir halaman (Joblog/Spool) sampai akhir menjadi 1 file .txt utuh">Mode</label>
          <select data-k="pages" title="Single = 1 layar saja | Multi-Page = sapu banyak halaman sampai Bottom / layar tidak berubah">
            <option value="" ${!isMulti ? "selected" : ""}>Single</option>
            <option value="all" ${isMulti ? "selected" : ""}>Multi-Page</option>
          </select>
        </div>
        <div style="grid-column:span 2;">${mk("Dump Filename", "file", isMulti ? "joblog_[ROW_INDEX].txt" : "dump_row_[ROW_INDEX].txt", "", "Nama file .txt di folder dump_log_dir (otomatis masuk [LAST_DUMP_FILE] &amp; @DUMPS)")}</div>
      </div>` + (isMulti ? `
      <div class="grid-4 mt-8">
        ${mk("Rows (opt)", "rows", "4-20", "", "Rentang baris isi per halaman (mis. 4-20 untuk buang header/footer berulang; kosong = semua baris)")}
        ${mk("End Text", "end", "Bottom", "", "Penanda berhenti (pisah | untuk banyak target, mis. Bottom|End of report). Berhenti otomatis juga saat layar tidak berubah.")}
        <div><label title="Tombol pindah halaman: PAGEDOWN = gulir bawah | PAGEUP = gulir atas | ENTER = lanjut halaman pakai Enter">Scroll Key</label>
          <select data-k="key" title="PAGEDOWN = gulir ke bawah | PAGEUP = gulir ke atas | ENTER = lanjut pakai Enter">
            <option value="PAGEDOWN" ${sk === "PAGEDOWN" ? "selected" : ""}>PAGEDOWN</option>
            <option value="PAGEUP" ${sk === "PAGEUP" ? "selected" : ""}>PAGEUP</option>
            <option value="ENTER" ${sk === "ENTER" ? "selected" : ""}>ENTER</option>
          </select>
        </div>
        ${mk("Max Pages", "max_pages", "100", "", "Batas maksimal halaman yang disapu (pengaman anti-infinite loop)")}
      </div>
      <div class="grid-3 mt-6">
        <div><label title="Yes = tulis header atas layar (baris sebelum Rows) 1x di paling atas file .txt | No = hanya baris isi">Keep Header</label>
          <select data-k="keep_header" title="Yes = simpan header layar 1x di awal file | No = lewati header">
            <option value="yes" ${kh === "yes" ? "selected" : ""}>Yes</option>
            <option value="no" ${kh === "no" ? "selected" : ""}>No</option>
          </select>
        </div>
        <div><label title="Yes = otomatis hapus baris ganda yang tumpang tindih antar halaman | No = gabung mentah">Remove Overlap</label>
          <select data-k="dedup" title="Yes = buang baris duplikat antar halaman | No = gabung apa adanya">
            <option value="yes" ${dd === "yes" ? "selected" : ""}>Yes</option>
            <option value="no" ${dd === "no" ? "selected" : ""}>No</option>
          </select>
        </div>
        ${mk("Filter (opt)", "filter", "e.g. CPF|MCH|ERROR", "", "Opsional: hanya simpan baris yang memuat salah satu teks ini (pisah |); kosong = simpan semua baris")}
      </div>` : "");
    }
    else if (s.type === "zip_files") {
      body.innerHTML = `<div class="grid-3">
        <div style="grid-column:span 2;">${mk("Files / Dynamic Tokens (separate with ;)", "files", "@DUMPS; @ERRORS; @LOG")}</div>
        ${mk("Max Size (MB)", "max_mb", "10")}
      </div>
      <div class="preset-chips">
        <button type="button" class="preset-chip" data-addtok="@DUMPS" data-tokfield="files">+ @DUMPS</button>
        <button type="button" class="preset-chip" data-addtok="@ERRORS" data-tokfield="files">+ @ERRORS</button>
        <button type="button" class="preset-chip" data-addtok="@SNAPS" data-tokfield="files">+ @SNAPS</button>
        <button type="button" class="preset-chip" data-addtok="@LOG" data-tokfield="files">+ @LOG</button>
        <button type="button" class="preset-chip" data-addtok="@EXCEL" data-tokfield="files">+ @EXCEL</button>
        <button type="button" class="preset-chip" data-addtok="@ARTIFACTS" data-tokfield="files">+ @ARTIFACTS</button>
      </div>
      <div class="mt-8">${mk("Output ZIP Name / Path (empty = auto in logs\\mail_pack)", "out", "dump_pack_[TIMESTAMP].zip")}</div>`;
    }
    else if (s.type === "send_email") {
      const mOpts = ['<option value="">Default</option>']
        .concat(mailProfilesCache.map(mp => `<option value="${escAttr(mp.alias)}" ${mp.alias === (s.profile || "") ? "selected" : ""}>${escAttr(mp.alias)} (${mp.has_session ? "Ready" : "Login"})</option>`));
      if (s.profile && !mailProfilesCache.some(mp => mp.alias === s.profile)) {
        mOpts.push(`<option value="${escAttr(s.profile)}" selected>${escAttr(s.profile)} (Missing)</option>`);
      }
      body.innerHTML = `
        <div class="grid-3">
          <div><label title="Profil akun pengirim Outlook Web dari Tab 4. Assets">Sender (OWA)</label><div class="row"><select data-k="profile" style="flex:1;" title="Pilih profil pengirim OWA atau Default (profil pertama)">${mOpts.join("")}</select><button class="btn btn-sm" type="button" data-act="refmail" title="Muat ulang daftar profil email">&#8635;</button></div></div>
          <div><label title="Send Now = kirim langsung | Draft = simpan ke Draft Outlook">Delivery</label><select data-k="action" title="Send Now = langsung kirim | Draft = simpan sebagai Draft">
            <option value="send" ${(s.action || "send") !== "draft" ? "selected" : ""}>Send Now</option>
            <option value="draft" ${s.action === "draft" ? "selected" : ""}>Draft</option>
          </select></div>
          <div><label title="ZIP = gabung seluruh lampiran jadi 1 file ZIP | Raw Files = lampirkan file asli terpisah">Attachments</label><select data-k="zip" title="ZIP = bungkus otomatis jadi 1 file .zip | Raw Files = kirim file asli satu per satu">
            <option value="yes" ${(s.zip || "yes") !== "no" ? "selected" : ""}>ZIP</option>
            <option value="no" ${s.zip === "no" ? "selected" : ""}>Raw Files</option>
          </select></div>
        </div>
        <div class="grid-3 mt-8">
          ${mk("To (separate with ;)", "to", "ops@bank.co.id; pic@bank.co.id")}
          ${mk("CC (optional)", "cc", "spv@bank.co.id")}
          ${mk("BCC (optional)", "bcc", "")}
        </div>
        <div class="mt-8">${mk("Subject", "subject", "RPA Report [ROW_INDEX] - [TIMESTAMP]")}</div>
        <div class="mt-8"><label>Message Body (supports [VAR] &amp; multi-line)</label><textarea data-k="body" style="height:76px;font-family:inherit;font-size:12.5px;" placeholder="Process completed.\nAttached are the error dumps in 1 ZIP file.">${escAttr(s.body || "")}</textarea></div>
        <div class="mt-8">${mk("Attachments / Dynamic Tokens (separate with ;)", "attach", "@DUMPS; @ERRORS; @LOG")}</div>
        <div class="preset-chips">
          <button type="button" class="preset-chip" data-addtok="@DUMPS" data-tokfield="attach">+ @DUMPS</button>
          <button type="button" class="preset-chip" data-addtok="@ERRORS" data-tokfield="attach">+ @ERRORS</button>
          <button type="button" class="preset-chip" data-addtok="@ARTIFACTS" data-tokfield="attach">+ @ARTIFACTS</button>
          <button type="button" class="preset-chip" data-addtok="@EXCEL" data-tokfield="attach">+ @EXCEL</button>
          <button type="button" class="preset-chip" data-addtok="@LOG" data-tokfield="attach">+ @LOG</button>
          <button type="button" class="preset-chip" data-addtok="[LAST_DUMP_FILE]" data-tokfield="attach">+ [LAST_DUMP_FILE]</button>
          <button type="button" class="preset-chip" data-addtok="[LAST_ERR_IMG]" data-tokfield="attach">+ [LAST_ERR_IMG]</button>
          <button type="button" class="preset-chip" data-addtok="[LAST_ZIP_FILE]" data-tokfield="attach">+ [LAST_ZIP_FILE]</button>
        </div>
        <div class="grid-3 mt-8">
          ${mk("ZIP Filename (optional)", "zip_name", "dump_pack_[TIMESTAMP].zip")}
          ${mk("Max Size (MB)", "max_mb", "10")}
          <div><label title="Always = tetap kirim walau lampiran kosong | If Files &gt; 0 = batal kirim jika tidak ada file lampiran">Send Condition</label><select data-k="only_if_files" title="Always = selalu kirim | If Files &gt; 0 = hanya kirim jika ada file lampiran">
            <option value="no" ${(s.only_if_files || "no") !== "yes" ? "selected" : ""}>Always</option>
            <option value="yes" ${s.only_if_files === "yes" ? "selected" : ""}>If Files &gt; 0</option>
          </select></div>
        </div>`;
    }
    else if (s.type === "log") body.innerHTML = mk("Log Message", "msg", "e.g. Processing row [ROW_INDEX]");
    else if (s.type === "pause") body.innerHTML = mk("Breakpoint Note (optional)", "msg", "e.g. Verify screen before continuing");
    else if (s.type === "popup") body.innerHTML = `<div class="grid-2">${mk("Popup Message", "msg", "e.g. Process completed.")}${mk("Dialog Title", "title", "RPA Notification")}</div>`;
    else if (s.type === "ask") {
      const isInputDlg = String(s.input || "no").toLowerCase() === "yes";
      if (isInputDlg) {
        body.innerHTML = `<div class="grid-2">${mk("Store Input to Variable", "var", "TGL_VALUTA", "", "Nama variabel tempat menyimpan teks yang diketik operator")}${mk("Default Value (optional)", "default", "e.g. [TODAY]", "", "Nilai awal yang otomatis terisi di kotak input operator")}</div>
        <div class="grid-2 mt-8">${mk("Prompt Message", "msg", "Masukkan Tanggal Valuta (DDMMYY):", "", "Instruksi yang tampil di kotak input operator")}${mk("Dialog Title", "title", "Input Operator RPA")}</div>`;
      } else {
        body.innerHTML = `<div class="grid-2">${mk("Store Choice to Variable", "var", "CHOICE")}${mk("Buttons (separate with |)", "buttons", "CONTINUE | STOP")}${mk("Confirmation Message", "msg", "Continue execution?")}${mk("Dialog Title", "title", "RPA Confirmation")}</div>`;
      }
    }
    else if (s.type === "while" || s.type === "do_while") {
      const wm = (String(s.mode || "fast").toLowerCase() === "monitor") ? "monitor" : "fast";
      s.mode = wm;
      if (wm === "monitor") {
        s.max_loop = "0";
        if (!String(s.interval || "").trim()) s.interval = "10s";
        if (s.max_wait === undefined || s.max_wait === null || String(s.max_wait).trim() === "") s.max_wait = "1h";
        body.innerHTML = `<div class="grid-2">
          ${renderDurationPickerHTML("interval", s.interval, { label: "Check Interval", defNum: 10, defUnit: "s", units: ["ms", "s", "m", "h", "d"], presets: [{ lbl: "5s", val: "5s" }, { lbl: "10s", val: "10s" }, { lbl: "30s", val: "30s" }, { lbl: "1m", val: "1m" }, { lbl: "5m", val: "5m" }] })}
          ${renderDurationPickerHTML("max_wait", s.max_wait, { label: "Max Wait", defNum: 1, defUnit: "h", allowUnlimited: true, units: ["ms", "s", "m", "h", "d"], presets: [{ lbl: "Unlimited", val: "0" }, { lbl: "15m", val: "15m" }, { lbl: "1h", val: "1h" }, { lbl: "4h", val: "4h" }, { lbl: "8h", val: "8h" }] })}
        </div>
        <div class="hint" style="color:#67e8f9;">Mode Monitor melaporkan status &amp; hitung mundur langsung ke <b>Tab 3. Monitor</b> tanpa batas putaran (cukup dibatasi Max Wait / Unlimited). Variabel: <code>[MONITOR_LOOP]</code> &amp; <code>[MONITOR_ELAPSED]</code>.</div>`;
      } else {
        if (!String(s.max_loop ?? "").trim() || s.max_loop === "0") s.max_loop = s.type === "do_while" ? "10" : "5";
        body.innerHTML = `<div><label>Max Loops (min 1)</label><input type="number" min="1" data-k="max_loop" value="${escAttr(s.max_loop)}" placeholder="5"></div>`;
      }
    }
    else if (s.type === "raw") body.innerHTML = mk("Raw DSL Line", "raw", "", "", "Baris perintah DSL mentah (digunakan jika sintaks kustom tidak dikenali editor visual)");

    const modeBarHTML = renderStepModeBarHTML(s, def.label);
    if (modeBarHTML) body.insertAdjacentHTML("afterbegin", modeBarHTML);
    const modeSwitchSel = body.querySelector('[data-mode-switch="1"]');
    if (modeSwitchSel) {
      modeSwitchSel.addEventListener("change", () => {
        pushUndoSnapshot();
        switchStepUnifiedMode(s, modeSwitchSel.value);
        renderEditor();
        onAfterStepChange();
      });
    }

    body.querySelectorAll("input,select,textarea").forEach(inp => {
      if (inp.dataset.k) {
        inp.addEventListener("focus", () => { lastFocusedInput = inp; });
        if (inp.type === "checkbox") {
          inp.addEventListener("change", () => { pushUndoSnapshot(); s[inp.dataset.k] = inp.checked ? "True" : "False"; renderEditor(); onAfterStepChange(); });
        } else if (inp.tagName === "SELECT") {
          inp.addEventListener("change", () => {
            pushUndoSnapshot();
            s[inp.dataset.k] = inp.value;
            if (inp.dataset.k === "scroll_keys" && inp.value === "default") { s.key_down = ""; s.key_up = ""; }
            if (inp.dataset.k === "after_scroll" && inp.value === "off") { s.scroll_sub = ""; }
            renderEditor(); onAfterStepChange();
          });
        } else {
          inp.addEventListener("input", () => { s[inp.dataset.k] = inp.value; onAfterStepChange(false); });
          if (inp.dataset.k === "max_loop") {
            inp.addEventListener("blur", () => {
              const isMon = String(s.mode || "fast").toLowerCase() === "monitor";
              const n = parseInt(String(inp.value || "").trim(), 10);
              const safe = isMon ? ((!isNaN(n) && n >= 0) ? String(n) : "0") : ((!isNaN(n) && n >= 1) ? String(n) : "5");
              inp.value = safe; s.max_loop = safe; onAfterStepChange(true);
            });
          }
        }
      }
    });
    wireDurationPickers(body, s, (needFull = false) => { if (needFull) renderEditor(); onAfterStepChange(needFull); });
    const fillModeSel = body.querySelector('[data-fill-mode="1"]');
    if (fillModeSel) {
      fillModeSel.addEventListener("change", () => {
        pushUndoSnapshot();
        applyFillClearMode(s, fillModeSel.value);
        onAfterStepChange(true);
      });
    }
    const occSel = body.querySelector('[data-occ-sel="1"]');
    if (occSel) {
      occSel.addEventListener("change", () => {
        pushUndoSnapshot();
        s.occurrence = occSel.value === "custom" ? "2" : occSel.value;
        renderEditor();
        onAfterStepChange(true);
      });
    }
    const bOpenSub = body.querySelector('[data-act="open-sub"]');
    if (bOpenSub) bOpenSub.onclick = () => { if (s.sub && cfgObj.subs[s.sub]) selectSection("sub:" + s.sub); };
    const bNewSub = body.querySelector('[data-act="new-sub"]');
    if (bNewSub) bNewSub.onclick = () => { addSubroutine(); };
    const bRefAuth = body.querySelector('[data-act="refauth"]');
    if (bRefAuth) bRefAuth.onclick = () => refreshAuthAliases(true);
    const bRefMail = body.querySelector('[data-act="refmail"]');
    if (bRefMail) bRefMail.onclick = () => refreshMailProfilesCache(true);
    body.querySelectorAll("[data-addtok]").forEach(btn => {
      btn.onclick = () => {
        const tok = btn.dataset.addtok;
        const fld = btn.dataset.tokfield || "attach";
        const cur = String(s[fld] || "").trim();
        const parts = cur ? cur.split(";").map(x => x.trim()).filter(Boolean) : [];
        if (!parts.includes(tok)) parts.push(tok);
        pushUndoSnapshot();
        s[fld] = parts.join("; ");
        renderEditor(); onAfterStepChange();
      };
    });

    const bSingleFill = body.querySelector('[data-act="single-fill"]');
    if (bSingleFill) bSingleFill.onclick = () => {
      const firstActive = (s.slots || []).find(x => !x.disabled && x.value) || (s.slots || [])[0] || {};
      pushUndoSnapshot();
      s.value = firstActive.value || "";
      s.dir = firstActive.dir || "right";
      s.slot = firstActive.slot || "1";
      s.line = "1";
      s.spec = firstActive.spec || "";
      s.field_exit = firstActive.field_exit || "no";
      s.erase = firstActive.erase || "yes";
      s.slots = [];
      renderEditor(); onAfterStepChange();
    };
    card.appendChild(body);

    if (s.type === "fill" && Array.isArray(s.slots) && s.slots.length > 0) {
      card.appendChild(renderSubFillSlotsDOM(s, (needFull = true) => { if (needFull) renderEditor(); onAfterStepChange(needFull); }));
    }
    if (s.type === "lookup") {
      card.appendChild(renderLookupBuilderDOM(s, (needFull = true) => { if (needFull) renderEditor(); onAfterStepChange(needFull); }));
    }
    if (["if", "while", "do_while"].includes(s.type)) {
      card.appendChild(renderCondBuilderDOM(s, (needFull = true) => { if (needFull) renderEditor(); onAfterStepChange(needFull); }));
    }
    if (def.hint) {
      card.insertAdjacentHTML("beforeend", `<div class="step-hint">${escAttr(def.hint)}</div>`);
    }

    if (s.type === "if") {
      s.thenSteps = s.thenSteps || []; s.elseSteps = s.elseSteps || [];
      const nbThen = document.createElement("div");
      const isT1 = activePickerTarget?.listRef === s.thenSteps;
      nbThen.className = "nested-box" + (isT1 ? " picker-target" : "");
      nbThen.innerHTML = `<div class="nested-label"><span>IF TRUE (THEN)${isT1 ? ' <b style="color:var(--accent)">[PICKER TARGET]</b>' : ""}</span><div class="row" style="gap:4px;"><button class="btn btn-sm ${isT1 ? "btn-primary" : ""}" data-p="1">${isT1 ? "Target Active" : "Target Picker"}</button><button class="btn btn-sm" data-a="1">+ Action</button></div></div>`;
      nbThen.querySelector('[data-p="1"]').onclick = () => isT1 ? clearPickerTarget() : setPickerTarget(s.thenSteps, `${pathPrefix} > ${idx + 1}.if(THEN)`);
      nbThen.querySelector('[data-a="1"]').onclick = () => openPalette(s.thenSteps);
      attachNestedDropZone(nbThen, s.thenSteps, s);
      nbThen.appendChild(buildStepContainerDOM(s.thenSteps, s, `${pathPrefix} > ${idx + 1}.if(THEN)`, "", `${stepEnginePath}.then`));
      card.appendChild(nbThen);

      const nbElse = document.createElement("div");
      const isT2 = activePickerTarget?.listRef === s.elseSteps;
      nbElse.className = "nested-box" + (isT2 ? " picker-target" : "");
      nbElse.innerHTML = `<div class="nested-label"><span>IF FALSE (ELSE — optional)${isT2 ? ' <b style="color:var(--accent)">[PICKER TARGET]</b>' : ""}</span><div class="row" style="gap:4px;"><button class="btn btn-sm ${isT2 ? "btn-primary" : ""}" data-p="2">${isT2 ? "Target Active" : "Target Picker"}</button><button class="btn btn-sm" data-a="2">+ Action</button></div></div>`;
      nbElse.querySelector('[data-p="2"]').onclick = () => isT2 ? clearPickerTarget() : setPickerTarget(s.elseSteps, `${pathPrefix} > ${idx + 1}.if(ELSE)`);
      nbElse.querySelector('[data-a="2"]').onclick = () => openPalette(s.elseSteps);
      attachNestedDropZone(nbElse, s.elseSteps, s);
      nbElse.appendChild(buildStepContainerDOM(s.elseSteps, s, `${pathPrefix} > ${idx + 1}.if(ELSE)`, "", `${stepEnginePath}.else`));
      card.appendChild(nbElse);
    } else if (s.type === "while" || s.type === "do_while") {
      s.steps = s.steps || [];
      const nbL = document.createElement("div");
      const isTL = activePickerTarget?.listRef === s.steps;
      nbL.className = "nested-box" + (isTL ? " picker-target" : "");
      nbL.innerHTML = `<div class="nested-label"><span>LOOP STEPS${isTL ? ' <b style="color:var(--accent)">[PICKER TARGET]</b>' : ""}</span><div class="row" style="gap:4px;"><button class="btn btn-sm ${isTL ? "btn-primary" : ""}" data-p="3">${isTL ? "Target Active" : "Target Picker"}</button><button class="btn btn-sm" data-a="3">+ Action</button></div></div>`;
      nbL.querySelector('[data-p="3"]').onclick = () => isTL ? clearPickerTarget() : setPickerTarget(s.steps, `${pathPrefix} > ${idx + 1}.${s.type}`);
      nbL.querySelector('[data-a="3"]').onclick = () => openPalette(s.steps);
      attachNestedDropZone(nbL, s.steps, s);
      nbL.appendChild(buildStepContainerDOM(s.steps, s, `${pathPrefix} > ${idx + 1}.${s.type}`, "", `${stepEnginePath}.steps`));
      card.appendChild(nbL);
    }

    wrap.appendChild(card);
  });
  return wrap;
}

/* ==================== PLAY & MODE DEBUG MULTI-BREAKPOINT ==================== */
function countAllBreakpoints(cfg) {
  let n = 0;
  const walk = (arr) => {
    for (const s of (arr || [])) {
      if (s.breakpoint && !s.disabled) n++;
      if (s.thenSteps) walk(s.thenSteps);
      if (s.elseSteps) walk(s.elseSteps);
      if (s.steps) walk(s.steps);
    }
  };
  if (!cfg) return 0;
  walk(cfg.setup); walk(cfg.loop); walk(cfg.end); walk(cfg.on_error);
  Object.values(cfg.subs || {}).forEach(walk);
  return n;
}
function updateBreakpointCountUI() {
  const el = document.getElementById("bp-count-lbl");
  if (el) el.textContent = String(countAllBreakpoints(cfgObj));
  syncAllButtonStates();
}
function clearAllBreakpoints() {
  if (!cfgObj) return;
  pushUndoSnapshot();
  const walk = (arr) => {
    for (const s of (arr || [])) {
      if (s.breakpoint) delete s.breakpoint;
      if (s.thenSteps) walk(s.thenSteps);
      if (s.elseSteps) walk(s.elseSteps);
      if (s.steps) walk(s.steps);
    }
  };
  walk(cfgObj.setup); walk(cfgObj.loop); walk(cfgObj.end); walk(cfgObj.on_error);
  Object.values(cfgObj.subs || {}).forEach(walk);
  currentDebugHitPath = "";
  if (designerWorkspaceMode === "debug") renderDebugWorkbench(); else renderEditor();
  onAfterStepChange();
  toast("Semua Breakpoint telah dibersihkan.");
}

async function startMultiBreakpointDebug() {
  if (!cfgObj) return;
  const sess = (
    (designerWorkspaceMode === "debug" ? document.getElementById("dbg-session-sel")?.value : document.getElementById("pick-session")?.value)
    || cfgObj?.headers?.session || "A"
  ).toUpperCase();
  if (busySessionsSet.has(sess)) {
    toast(`Sesi PC5250 ${sess} sedang dipakai job lain. Pilih sesi lain di Screen Picker atau hentikan job tersebut dahulu.`, true);
    return;
  }
  normalizeAllStepsConditions(cfgObj);
  if (!checkProductionGate(sess)) return;
  const scopeVal = document.getElementById("dbg-scope-sel")?.value || "section";
  const debugScope = scopeVal === "section" ? "section" : "full";
  const useRealData = scopeVal === "full_row1";
  const bpCnt = countAllBreakpoints(cfgObj);

  const r = await api("/api/debug/run", {
    cfg: cfgObj,
    steps: getActiveStepList() || [],
    session: sess,
    label: `BP_${activeSection}`,
    sample_vars: getSampleRowVars(),
    debug_mode: true,
    debug_scope: debugScope,
    active_section: activeSection,
    use_real_data: useRealData
  });
  if (r.status !== "OK") {
    playBeep("error");
    if (r.errors && r.errors.length) showSafetyGateModal(r, "Gagal Debug Multi-BP — Pre-Flight Safety Gate");
    toast("GAGAL DEBUG: " + (r.msg || "Cek detail validasi."), true);
    return;
  }
  activeDebugJobId = r.job_id || null;
  wasDebugJobRunning = true;
  lastRefreshedDebugJobId = "";
  if (designerWorkspaceMode !== "debug") {
    document.getElementById("bottom-debug-bar").style.display = "flex";
  }
  toast(`Mode Debug Multi-BP aktif (${bpCnt} breakpoint) di Sesi ${sess}...`);
  pollRunnerStatus();
}

async function sendDebugAction(action) {
  const r = await api("/api/debug/action", { action, job_id: activeDebugJobId });
  if (r.status !== "OK") { toast(r.msg || "Gagal kirim perintah debug.", true); return; }
  if (action === "continue") toast("Melanjutkan ke Breakpoint berikutnya...");
  else if (action === "step") toast("Step Over: menjalankan 1 langkah...");
  else toast("Menghentikan sesi Debug...");
  pollRunnerStatus();
}

async function refreshScreenAfterPlay() {
  if (activeMainTab !== "designer") return;
  if (designerWorkspaceMode === "debug") {
    await manualRefreshDebugScreen(true);
    return;
  }
  if (!screenLines.length) {
    await grabLiveScreen({ silent: true });
  } else {
    await termRefresh(true);
  }
}

async function runStepsInDesigner(stepsArr, label = "STEPS") {
  const active = (stepsArr || []).filter(st => st && !st.disabled);
  if (!active.length) { toast("Tidak ada langkah aktif yang bisa dijalankan (cek apakah sedang OFF/disabled).", true); return; }
  const sess = (
    (designerWorkspaceMode === "debug" ? document.getElementById("dbg-session-sel")?.value : document.getElementById("pick-session")?.value)
    || cfgObj?.headers?.session || "A"
  ).toUpperCase();
  if (busySessionsSet.has(sess)) { toast(`Sesi ${sess} sedang sibuk. Pilih sesi lain atau hentikan job aktif dahulu.`, true); return; }
  normalizeAllStepsConditions(cfgObj);
  if (!checkProductionGate(sess)) return;
  const r = await api("/api/debug/run", {
    cfg: cfgObj, steps: active, session: sess, label, sample_vars: getSampleRowVars(),
    debug_mode: false, debug_scope: "step"
  });
  if (r.status !== "OK") {
    playBeep("error");
    if (r.errors && r.errors.length) showSafetyGateModal(r, "Pre-Flight Safety Gate — Play Blocked");
    toast("GAGAL PLAY: " + (r.msg || "Cek detail validasi."), true);
    return;
  }
  activeDebugJobId = r.job_id || null;
  wasDebugJobRunning = true;
  lastRefreshedDebugJobId = "";
  if (designerWorkspaceMode !== "debug") {
    document.getElementById("bottom-debug-bar").style.display = "flex";
  }
  toast(`Menjalankan ${active.length} langkah (${label}) di Sesi ${sess}...`);
  pollRunnerStatus();
}

async function playStepInDesigner(stepObj, label) {
  if (stepObj.disabled) { toast("Langkah ini sedang nonaktif (OFF). Aktifkan dulu untuk menjalankan.", true); return; }
  return runStepsInDesigner([stepObj], label);
}

function toggleDebugLogDrawer() {
  const dr = document.getElementById("dbg-log-drawer");
  if (!dr) return;
  dr.style.display = dr.style.display === "none" ? "block" : "none";
}
function closeBottomDebugBar() {
  const bar = document.getElementById("bottom-debug-bar");
  const dr = document.getElementById("dbg-log-drawer");
  if (bar) bar.style.display = "none";
  if (dr) dr.style.display = "none";
}
async function openDebugVarsModal() {
  await refreshDebugVarsModal();
  openModal("dbg-vars-modal");
}
async function refreshDebugVarsModal() {
  const r = await api("/api/debug/vars");
  const vmap = r.vars || {};
  const keys = Object.keys(vmap);
  document.getElementById("btn-dbg-vars").textContent = `Vars (${keys.length})`;
  const body = document.getElementById("dbg-vars-body");
  if (!keys.length) {
    body.innerHTML = '<div style="color:var(--muted);padding:12px;">Belum ada variabel tersimpan di sesi debug ini.</div>';
    return;
  }
  body.innerHTML = `<table style="width:100%;border-collapse:collapse;"><thead><tr><th style="text-align:left;padding:6px;border-bottom:1px solid var(--border);color:var(--muted);">Variable</th><th style="text-align:left;padding:6px;border-bottom:1px solid var(--border);color:var(--muted);">Value</th></tr></thead><tbody>` +
    keys.map(k => `<tr><td style="padding:6px;border-bottom:1px solid var(--border-soft);color:#6ee7b7;">[${escAttr(k)}]</td><td style="padding:6px;border-bottom:1px solid var(--border-soft);color:#fff;">${escAttr(String(vmap[k]))}</td></tr>`).join("") + `</tbody></table>`;
}
async function resetDebugSessionVars() {
  await api("/api/debug/reset_vars", {});
  document.getElementById("btn-dbg-vars").textContent = "Vars (0)";
  toast("Variabel sesi debug di-reset.");
}

/* ==================== DIRECT FOLDER configs\ MANAGEMENT ==================== */
async function refreshConfigList(selectPath = "") {
  const r = await api("/api/configs");
  configFilesList = r.configs || [];
  const runSel = document.getElementById("run-cfg-select");
  const modSel = document.getElementById("mod-file-select");
  const prevRun = selectPath || runSel.value;
  const prevMod = selectPath || cfgObj?.filePath || modSel.value;

  const optsHtml = configFilesList.length
    ? configFilesList.map(c => `<option value="${escAttr(c.path)}">${escAttr(c.label)}</option>`).join("")
    : '<option value="">(configs\\ is empty — create one in Designer)</option>';

  runSel.innerHTML = optsHtml;
  modSel.innerHTML = optsHtml;

  if (prevRun && configFilesList.some(c => c.path === prevRun)) runSel.value = prevRun;
  if (prevMod && configFilesList.some(c => c.path === prevMod)) modSel.value = prevMod;

  if (!cfgObj) {
    if (configFilesList.length) await loadConfigIntoDesigner(configFilesList[0].path, true);
    else { cfgObj = emptyCfgObject("", ""); renderAllDesigner(); markModDirty(false); }
  }
  if (configFilesList.length && activeMainTab === "run" && document.querySelector('input[name="runSrc"]:checked')?.value === "file") {
    loadRunnerConfigHeaders();
  }
}

async function loadConfigIntoDesigner(path, silent = false) {
  if (!path) return;
  const r = await api("/api/configs/read", { path });
  if (r.status !== "OK") { if (!silent) toast(r.msg, true); return; }
  cfgObj = r.cfg;
  normalizeAllStepsConditions(cfgObj);
  undoStack = []; redoStack = [];
  clearPickerTarget();
  renderAllDesigner();
  markModDirty(false);
  if (cfgObj?.headers?.source_path) autoLoadDesignerExcelCols(cfgObj.headers.source_path, cfgObj.headers.source_sheet || "");
  loadLiveExcelStrip(false);
  if (!silent) toast(`Config dimuat dari ${path}`);
}

function renderAllDesigner() {
  if (!cfgObj) return;
  const modSel = document.getElementById("mod-file-select");
  if (modSel && cfgObj.filePath && Array.from(modSel.options).some(o => o.value === cfgObj.filePath)) {
    modSel.value = cfgObj.filePath;
  }
  const nmInp = document.getElementById("mod-name-input");
  if (nmInp) { nmInp.value = cfgObj.name || ""; nmInp.classList.remove("err-border"); }
  updateTargetPathHint();
  renderSubList();
  if (designerWorkspaceMode === "debug") renderDebugWorkbench();
  else renderEditor();
  onAfterStepChange(true);
}

async function onModFileSelectChange(path) {
  if (!path) return;
  if (modDirty && !confirm("Perubahan di config aktif belum disimpan ke folder configs\\. Pindah file dan abaikan perubahan?")) {
    const modSel = document.getElementById("mod-file-select");
    if (cfgObj?.filePath) modSel.value = cfgObj.filePath;
    return;
  }
  await loadConfigIntoDesigner(path, false);
}

function onModuleNameInput(val) {
  if (!cfgObj) return;
  cfgObj.name = val;
  document.getElementById("mod-name-input")?.classList.remove("err-border");
  updateTargetPathHint();
  markModDirty(true);
}

function promptRenameWorkflow() {
  if (!cfgObj) return false;
  const cur = cfgObj.name || "";
  const ans = prompt("Nama file workflow (akan disimpan di folder configs\\):", cur || "workflow_baru");
  if (ans === null) return false;
  const clean = cleanConfigName(ans);
  if (!clean) { toast("Nama workflow tidak valid.", true); return false; }
  onModuleNameInput(clean);
  const nmInp = document.getElementById("mod-name-input");
  if (nmInp) nmInp.value = clean;
  const modSel = document.getElementById("mod-file-select");
  if (modSel && !cfgObj.filePath) {
    let opt = modSel.querySelector('option[value="__NEW__"]');
    if (!opt) {
      opt = document.createElement("option");
      opt.value = "__NEW__";
      modSel.insertBefore(opt, modSel.firstChild);
    }
    opt.textContent = `${clean} (unsaved)`;
    modSel.value = "__NEW__";
  }
  toast(`Nama workflow: ${clean} (klik Save untuk menyimpan).`);
  return true;
}

function newConfigInDesigner() {
  if (modDirty && !confirm("Perubahan saat ini belum disimpan. Buat workflow baru?")) return;
  const ans = prompt("Nama workflow baru (disimpan di folder configs\\):", "workflow_baru");
  if (ans === null) return;
  const clean = cleanConfigName(ans) || "workflow_baru";
  cfgObj = emptyCfgObject(clean, "");
  undoStack = []; redoStack = [];
  activeSection = "setup";
  const modSel = document.getElementById("mod-file-select");
  if (modSel) {
    let opt = modSel.querySelector('option[value="__NEW__"]');
    if (!opt) {
      opt = document.createElement("option");
      opt.value = "__NEW__";
      modSel.insertBefore(opt, modSel.firstChild);
    }
    opt.textContent = `${clean} (unsaved)`;
    modSel.value = "__NEW__";
  }
  renderAllDesigner(); markModDirty(true);
  toast(`Workflow '${clean}' siap. Tambah langkah atau buka Settings, lalu klik Save (Ctrl+S).`);
}

async function deleteCurrentConfigFile() {
  if (!cfgObj?.filePath) { toast("Config belum tersimpan di folder configs\\.", true); return; }
  if (!confirm(`Hapus permanen file '${cfgObj.filePath}'?`)) return;
  const r = await api("/api/configs/delete", { path: cfgObj.filePath });
  if (r.status === "OK") {
    toast(`File ${cfgObj.filePath} dihapus.`);
    cfgObj = null;
    await refreshConfigList();
  } else toast("GAGAL: " + r.msg, true);
}

async function saveModuleToDisk() {
  if (!cfgObj) return;
  let safe = cleanConfigName(cfgObj.name);
  if (!safe) {
    if (!promptRenameWorkflow()) return;
    safe = cleanConfigName(cfgObj.name);
    if (!safe) return;
  }
  if (!manualEditorDirty) normalizeAllStepsConditions(cfgObj);
  const textToSave = manualEditorDirty ? document.getElementById("code-preview").value : "";
  const payload = { path: getTargetSavePath(cfgObj), name: safe };
  if (manualEditorDirty) payload.text = textToSave;
  else payload.cfg = cfgObj;

  const res = await api("/api/configs/save", payload);
  if (res.status === "OK") {
    cfgObj.filePath = res.path;
    cfgObj.name = res.name || safe;
    if (manualEditorDirty) {
      const parsed = await api("/api/configs/parse_text", { text: textToSave, name: cfgObj.name, filePath: cfgObj.filePath });
      if (parsed.status === "OK") cfgObj = parsed.cfg;
    }
    setManualDirtyState(false); markModDirty(false);
    await refreshConfigList(res.path);
    renderAllDesigner();
    toast(`${res.replaced ? "Diperbarui" : "Tersimpan"}: ${res.path}`);
  } else toast("GAGAL SIMPAN: " + res.msg, true);
}

const LAYOUT_STORE_KEY = "rpa_as400_layout_v4";
let pickerZoomSteps = 0; // -2 to +5 (default 0 => 100%)
let pickerActionsCollapsed = false;

function loadLayoutPrefs() {
  try { return JSON.parse(localStorage.getItem(LAYOUT_STORE_KEY) || "{}"); }
  catch (e) { return {}; }
}
function saveLayoutPrefs(patch) {
  try {
    const cur = Object.assign(loadLayoutPrefs(), patch || {});
    localStorage.setItem(LAYOUT_STORE_KEY, JSON.stringify(cur));
  } catch (e) {}
}

function toggleRightDrawer() {
  rightDrawerOpen = !rightDrawerOpen;
  const rd = document.getElementById("right-drawer");
  const rz = document.getElementById("resizer-right");
  if (rd) rd.style.display = rightDrawerOpen ? "flex" : "none";
  if (rz) rz.style.display = rightDrawerOpen ? "flex" : "none";
}

function togglePickerActionsBox() {
  pickerActionsCollapsed = !pickerActionsCollapsed;
  const el = document.getElementById("picker-actions-body");
  if (el) el.style.display = pickerActionsCollapsed ? "none" : "block";
}

function setRightDrawerWidthPx(px, persist = true) {
  const rd = document.getElementById("right-drawer");
  if (!rd) return;
  const maxW = Math.max(380, Math.round(window.innerWidth * 0.78));
  const clamped = Math.max(280, Math.min(maxW, Math.round(px)));
  rd.style.width = clamped + "px";
  if (persist) saveLayoutPrefs({ rightW: clamped });
}

function setRightDrawerPreset(kind) {
  if (!rightDrawerOpen) toggleRightDrawer();
  if (kind === "narrow") setRightDrawerWidthPx(380);
  else if (kind === "wide") setRightDrawerWidthPx(Math.round(window.innerWidth * 0.62));
  else setRightDrawerWidthPx(540);
}

function applyPickerZoom(stepVal, persist = true) {
  pickerZoomSteps = Math.max(-2, Math.min(6, Number(stepVal) || 0));
  const scale = 1 + pickerZoomSteps * 0.1;
  const grid = document.getElementById("screen-grid");
  if (grid) {
    grid.style.setProperty("--cell-font", (11 * scale).toFixed(1) + "px");
    grid.style.setProperty("--cell-w", (6.8 * scale).toFixed(2) + "px");
    grid.style.setProperty("--cell-h", Math.round(15 * scale) + "px");
  }
  const lbl = document.getElementById("pick-zoom-lbl");
  if (lbl) lbl.textContent = Math.round(scale * 100) + "%";
  if (persist) saveLayoutPrefs({ zoomStep: pickerZoomSteps });
}
function adjustPickerZoom(delta) {
  applyPickerZoom(pickerZoomSteps + delta, true);
}

function initDynamicLayoutResizers() {
  const prefs = loadLayoutPrefs();
  const sb = document.getElementById("designer-sidebar");
  const rd = document.getElementById("right-drawer");
  if (sb && prefs.sidebarW) sb.style.width = Math.max(130, Math.min(380, Number(prefs.sidebarW))) + "px";
  if (rd) setRightDrawerWidthPx(prefs.rightW || 520, false);
  const sg = document.getElementById("screen-grid");
  if (sg && prefs.gridH) sg.style.height = Math.max(110, Math.min(720, Number(prefs.gridH))) + "px";
  const sf = document.getElementById("scan-form-list");
  if (sf && prefs.scanH) sf.style.height = Math.max(80, Math.min(460, Number(prefs.scanH))) + "px";
  const rf = document.getElementById("raw-field-list");
  if (rf && prefs.rawH) rf.style.height = Math.max(70, Math.min(460, Number(prefs.rawH))) + "px";
  if (typeof prefs.zoomStep === "number") applyPickerZoom(prefs.zoomStep, false);
  else applyPickerZoom(0, false);

  // 1. Horizontal Resizer: Left Sidebar
  const rzL = document.getElementById("resizer-left");
  if (rzL && sb) {
    rzL.addEventListener("dblclick", () => { sb.style.width = "195px"; saveLayoutPrefs({ sidebarW: 195 }); });
    rzL.addEventListener("mousedown", (e) => {
      e.preventDefault();
      const startX = e.clientX, startW = sb.getBoundingClientRect().width;
      rzL.classList.add("is-resizing");
      document.body.classList.add("is-col-resizing");
      const onMove = (ev) => {
        const nextW = Math.max(130, Math.min(380, Math.round(startW + (ev.clientX - startX))));
        sb.style.width = nextW + "px";
      };
      const onUp = () => {
        rzL.classList.remove("is-resizing");
        document.body.classList.remove("is-col-resizing");
        saveLayoutPrefs({ sidebarW: Math.round(sb.getBoundingClientRect().width) });
        window.removeEventListener("mousemove", onMove);
        window.removeEventListener("mouseup", onUp);
      };
      window.addEventListener("mousemove", onMove);
      window.addEventListener("mouseup", onUp);
    });
  }

  // 2. Horizontal Resizer: Right Drawer (Screen Picker 5250 / Kode Config)
  const rzR = document.getElementById("resizer-right");
  if (rzR && rd) {
    rzR.addEventListener("dblclick", () => setRightDrawerWidthPx(520, true));
    rzR.addEventListener("mousedown", (e) => {
      e.preventDefault();
      const startX = e.clientX, startW = rd.getBoundingClientRect().width;
      rzR.classList.add("is-resizing");
      document.body.classList.add("is-col-resizing");
      const onMove = (ev) => {
        setRightDrawerWidthPx(startW + (startX - ev.clientX), false);
      };
      const onUp = () => {
        rzR.classList.remove("is-resizing");
        document.body.classList.remove("is-col-resizing");
        saveLayoutPrefs({ rightW: Math.round(rd.getBoundingClientRect().width) });
        window.removeEventListener("mousemove", onMove);
        window.removeEventListener("mouseup", onUp);
      };
      window.addEventListener("mousemove", onMove);
      window.addEventListener("mouseup", onUp);
    });
  }

  // 2B. Horizontal Resizer: Debug Workbench Left Pane (freely resizable 120px .. 85% width)
  const rzD = document.getElementById("resizer-dbg");
  const dbgL = document.getElementById("dbg-wb-left-pane");
  if (rzD && dbgL) {
    if (prefs.dbgLeftW) dbgL.style.width = Math.max(120, Math.min(Math.round(window.innerWidth * 0.85), Number(prefs.dbgLeftW))) + "px";
    rzD.addEventListener("dblclick", () => { dbgL.style.width = "44%"; saveLayoutPrefs({ dbgLeftW: 0 }); });
    rzD.addEventListener("mousedown", (e) => {
      e.preventDefault();
      const startX = e.clientX, startW = dbgL.getBoundingClientRect().width;
      rzD.classList.add("is-resizing");
      document.body.classList.add("is-col-resizing");
      const onMove = (ev) => {
        const maxW = Math.round(window.innerWidth * 0.85);
        dbgL.style.width = Math.max(120, Math.min(maxW, Math.round(startW + (ev.clientX - startX)))) + "px";
      };
      const onUp = () => {
        rzD.classList.remove("is-resizing");
        document.body.classList.remove("is-col-resizing");
        saveLayoutPrefs({ dbgLeftW: Math.round(dbgL.getBoundingClientRect().width) });
        window.removeEventListener("mousemove", onMove);
        window.removeEventListener("mouseup", onUp);
      };
      window.addEventListener("mousemove", onMove);
      window.addEventListener("mouseup", onUp);
    });
  }

  // 3. Vertical Resizers inside Screen Picker & Debug Workbench (dynamic viewport-aware ceiling)
  const vKeyMap = { "screen-grid": "gridH", "scan-form-list": "scanH", "raw-field-list": "rawH", "wb-screen-box": "wbScrH" };
  const vDefMap = { "screen-grid": 360, "scan-form-list": 170, "raw-field-list": 150, "wb-screen-box": 340 };
  const wbSc = document.getElementById("wb-screen-box");
  if (wbSc && prefs.wbScrH) wbSc.style.height = Math.max(90, Number(prefs.wbScrH)) + "px";
  if (typeof prefs.wbZoomStep === "number") applyWbScreenZoom(prefs.wbZoomStep, false);
  else applyWbScreenZoom(0, false);

  document.querySelectorAll(".v-resizer").forEach(vr => {
    const tid = vr.dataset.vtarget;
    const minH = Number(vr.dataset.vmin || 80);
    const staticMax = Number(vr.dataset.vmax || 600);
    vr.addEventListener("dblclick", () => {
      if (tid === "wb-screen-box") { fitWbScreen24Rows(); return; }
      const targetEl = document.getElementById(tid);
      if (!targetEl) return;
      const defH = vDefMap[tid] || 200;
      targetEl.style.height = defH + "px";
      if (vKeyMap[tid]) saveLayoutPrefs({ [vKeyMap[tid]]: defH });
    });
    vr.addEventListener("mousedown", (e) => {
      e.preventDefault();
      const targetEl = document.getElementById(tid);
      if (!targetEl) return;
      if (tid === "wb-screen-box" && wbBottomHidden) toggleWbBottomPane();
      const startY = e.clientY, startH = targetEl.getBoundingClientRect().height;
      vr.classList.add("is-resizing");
      document.body.classList.add("is-row-resizing");
      const onMove = (ev) => {
        let dynMax = staticMax;
        if (tid === "wb-screen-box") {
          const rightPane = document.getElementById("dbg-wb-right-pane");
          dynMax = rightPane ? Math.max(300, Math.round(rightPane.getBoundingClientRect().height - 76)) : Math.max(600, window.innerHeight - 160);
        }
        const nextH = Math.max(minH, Math.min(dynMax, Math.round(startH + (ev.clientY - startY))));
        targetEl.style.height = nextH + "px";
      };
      const onUp = () => {
        vr.classList.remove("is-resizing");
        document.body.classList.remove("is-row-resizing");
        if (vKeyMap[tid]) saveLayoutPrefs({ [vKeyMap[tid]]: Math.round(targetEl.getBoundingClientRect().height) });
        window.removeEventListener("mousemove", onMove);
        window.removeEventListener("mouseup", onUp);
      };
      window.addEventListener("mousemove", onMove);
      window.addEventListener("mouseup", onUp);
    });
  });
}

function setManualDirtyState(d) {
  manualEditorDirty = d;
  const st = document.getElementById("manual-status");
  if (st) { st.className = d ? "badge warn" : "badge"; st.textContent = d ? "Modified (Not Applied)" : "Synced"; }
  syncAllButtonStates();
}
function onManualCodeEdit() { setManualDirtyState(true); markModDirty(true); }
async function resetManualFromVisual() { setManualDirtyState(false); await onAfterStepChange(true); toast("Kode config disinkronkan ulang dari kartu."); }
async function applyManualCode(silent = false) {
  const r = await api("/api/configs/parse_text", { text: document.getElementById("code-preview").value, name: cfgObj?.name || "", filePath: cfgObj?.filePath || "" });
  if (r.status === "OK") {
    pushUndoSnapshot(); cfgObj = r.cfg; normalizeAllStepsConditions(cfgObj);
    clearPickerTarget(); setManualDirtyState(false);
    renderAllDesigner();
    if (!silent) toast("Kode manual diterapkan ke kartu visual.");
  }
}
function copyPreview() { navigator.clipboard.writeText(getCurrentDesignerConfigText()); toast("Kode config disalin."); }


/* ==================== DESIGNER MENU, COMPACT MODE & DEBUG WORKBENCH ==================== */
function closeAllDropdownMenus() {
  ["mod-more-menu", "subflows-dd-menu", "sec-tools-menu", "wb-opts-menu"].forEach(id => {
    document.getElementById(id)?.classList.remove("open");
  });
}
function toggleMoreMenu() {
  const m = document.getElementById("mod-more-menu");
  const open = !m?.classList.contains("open");
  closeAllDropdownMenus();
  if (m && open) m.classList.add("open");
}
function closeMoreMenu() { document.getElementById("mod-more-menu")?.classList.remove("open"); }
function toggleSubflowsMenu() {
  const m = document.getElementById("subflows-dd-menu");
  const open = !m?.classList.contains("open");
  closeAllDropdownMenus();
  if (m && open) m.classList.add("open");
}
function closeSubflowsMenu() { document.getElementById("subflows-dd-menu")?.classList.remove("open"); }
function toggleSecToolsMenu() {
  const m = document.getElementById("sec-tools-menu");
  const open = !m?.classList.contains("open");
  closeAllDropdownMenus();
  if (m && open) m.classList.add("open");
}
function closeSecToolsMenu() { document.getElementById("sec-tools-menu")?.classList.remove("open"); }
function toggleWbOptsMenu() {
  const m = document.getElementById("wb-opts-menu");
  const open = !m?.classList.contains("open");
  closeAllDropdownMenus();
  if (m && open) m.classList.add("open");
}
function closeWbOptsMenu() { document.getElementById("wb-opts-menu")?.classList.remove("open"); }
function togglePickerOptionsDrawer() {
  const dr = document.getElementById("picker-extra-opts");
  const btn = document.getElementById("btn-picker-opts");
  if (!dr) return;
  const open = dr.classList.toggle("open");
  if (btn) btn.classList.toggle("btn-blue", open);
}
document.addEventListener("click", () => closeAllDropdownMenus());

function toggleCompactCards() {
  compactCardsMode = !compactCardsMode;
  const setAll = (arr) => {
    for (const s of (arr || [])) {
      s._collapsed = compactCardsMode;
      if (s.thenSteps) setAll(s.thenSteps);
      if (s.elseSteps) setAll(s.elseSteps);
      if (s.steps) setAll(s.steps);
    }
  };
  const list = getActiveStepList();
  if (list) setAll(list);
  const btn = document.getElementById("btn-compact-cards");
  if (btn) btn.textContent = compactCardsMode ? "Detailed" : "Compact";
  renderEditor();
}

function countDisabledStepsRecursive(steps) {
  let n = 0;
  for (const s of (steps || [])) {
    if (!s) continue;
    if (s.disabled) n++;
    if (s.thenSteps) n += countDisabledStepsRecursive(s.thenSteps);
    if (s.elseSteps) n += countDisabledStepsRecursive(s.elseSteps);
    if (s.steps) n += countDisabledStepsRecursive(s.steps);
  }
  return n;
}

function syncHideDisabledUI() {
  const btn = document.getElementById("btn-hide-disabled");
  if (!btn) return;
  const list = getActiveStepList() || [];
  const disCnt = countDisabledStepsRecursive(list);
  const show = disCnt > 0 || hideDisabledSteps;
  btn.style.display = show ? "inline-flex" : "none";
  btn.classList.toggle("is-on", hideDisabledSteps);
  btn.textContent = hideDisabledSteps ? `OFF Hidden (${disCnt})` : `Hide OFF (${disCnt})`;
}

function toggleHideDisabledSteps() {
  hideDisabledSteps = !hideDisabledSteps;
  if (designerWorkspaceMode === "debug") {
    renderDebugWorkbench();
  } else {
    renderEditor();
  }
  syncHideDisabledUI();
}

function setDesignerWorkspaceMode(mode) {
  designerWorkspaceMode = mode === "debug" ? "debug" : "design";
  const isDbg = designerWorkspaceMode === "debug";
  const bodyDesign = document.getElementById("designer-design-body");
  const subnavBar = document.getElementById("des-subnav-bar");
  const wb = document.getElementById("designer-debug-workbench");
  const bDes = document.getElementById("btn-mode-design");
  const bDbg = document.getElementById("btn-mode-debug");
  const bRight = document.getElementById("btn-toggle-right");

  if (bodyDesign) bodyDesign.style.display = isDbg ? "none" : "flex";
  if (subnavBar) subnavBar.style.display = isDbg ? "none" : "flex";
  if (wb) wb.classList.toggle("active", isDbg);
  if (bDes) bDes.classList.toggle("active", !isDbg);
  if (bDbg) {
    bDbg.classList.toggle("active", isDbg);
    bDbg.classList.toggle("is-dbg", isDbg);
  }
  if (bRight) bRight.style.display = isDbg ? "none" : "flex";

  if (isDbg) {
    // Debug Workbench has its own full toolbar/status/log — hide Designer Row 1 Play bar
    closeBottomDebugBar();
    if (activeSection === "header" || activeSection === "tables") {
      activeSection = (cfgObj?.loop?.length) ? "loop" : "setup";
    }
    const dbgSess = document.getElementById("dbg-session-sel");
    const pickSess = document.getElementById("pick-session");
    if (dbgSess) dbgSess.value = pickSess?.value || cfgObj?.headers?.session || "A";
    syncDynamicVisibility();
    renderDebugWorkbench();
    refreshWorkbenchVarsFromApi();
  } else {
    renderEditor();
    syncDynamicVisibility();
  }
}

function getStepCompactSummary(s) {
  const t = s.type || "";
  if (t === "fill") {
    if (Array.isArray(s.slots) && s.slots.length) {
      const vals = s.slots.filter(x => !x.disabled).map(x => x.value || "_").join(" | ");
      return `"${s.label || ""}" -> [ ${vals} ]`;
    }
    return `"${s.label || ""}" = ${s.value || "(kosong)"}`;
  }
  if (t === "fill_row") return `"${s.match || ""}" = ${s.value || ""}`;
  if (t === "fill_at" || t === "type_at") return `(${s.row},${s.col}) = ${s.value || ""}`;
  if (t === "cursor_at") return `(${s.row}, ${s.col})`;
  if (t === "cursor_text") return `"${s.text || ""}"${s.rows ? ` [rows:${s.rows}]` : ""}${s.occurrence && s.occurrence !== "1" ? ` #${s.occurrence}` : ""}`;
  if (t === "read") return `[${s.var || ""}] = (${s.row},${s.col}, len ${s.len})`;
  if (t === "read_near") return `[${s.var || ""}] <- "${s.label || ""}" (${s.dir || "right"})`;
  if (t === "press") return String(s.key || "ENTER");
  if (t === "type") return String(s.value || "");
  if (t === "wait_text") return `"${s.text || ""}" (${s.timeout || "10s"})`;
  if (t === "wait_ready") return `${s.timeout || "15000"}ms`;
  if (t === "sleep") return `${s.sec || "1"}s`;
  if (t === "if") return `${s.cond || ""}`;
  if (t === "while" || t === "do_while") {
    return s.mode === "monitor"
      ? `[MONITOR ${s.interval || "10s"}, wait:${s.max_wait || "1h"}] ${s.cond || ""}`
      : `[max:${s.max_loop || 5}] ${s.cond || ""}`;
  }
  if (t === "lookup") return `[${s.table || ""}]`;
  if (t === "var") return `[${s.var || ""}] = ${s.op || "expr"}(${s.arg1 || s.expr || ""})`;
  if (t === "call") return `-> ${s.sub || ""}`;
  if (t === "use_auth") return `${s.alias || ""}`;
  if (t === "save" || t === "save_img") return `${s.col || ""} = ${s.value || ""}`;
  if (t === "mark") {
    const mm = String(s.mode || "field").toLowerCase();
    if (mm === "clear") return "clear all queued marks";
    const st = s.style || "fill";
    const lbl = s.label ? ` #${s.label}` : "";
    if (mm === "coord") return `[coord R${s.row || 1}${s.end_row && s.end_row !== s.row ? "-" + s.end_row : ""},C${s.col || 1},L${s.len || 10} | ${st}${lbl}]`;
    if (mm === "field") return `[field "${s.target || ""}" (${s.dir || "right"}#${s.slot || 1}) | ${st}${lbl}]`;
    return `[text "${s.text || ""}" (${s.occurrence || 1}) | ${st}${lbl}]`;
  }
  if (t === "snap" || t === "snap_err") return s.mode ? `[mode: ${s.mode}]` : "(default capture_mode)";
  if (t === "dump") {
    const isM = ["all", "multi", "multi-page", "multipage"].includes(String(s.pages || "").trim().toLowerCase());
    return isM ? `${s.file || "dump.txt"} [Multi-Page · ${String(s.key || "PAGEDOWN").toUpperCase()}${s.filter ? ` · flt:${s.filter}` : ""}]` : String(s.file || "dump.txt");
  }
  if (t === "log") return String(s.msg || "");
  if (t === "zip_files") return `${s.files || "@DUMPS"} -> ${s.out || "(auto.zip)"}`;
  if (t === "send_email") return `[${s.profile || "DEFAULT"}|${s.action || "send"}] -> ${s.to || ""} (${s.attach || "no attach"})`;
  if (t === "popup") return `"${s.msg || ""}"`;
  if (t === "ask") return `[${s.var || ""}] "${s.msg || ""}"`;
  if (t === "pause") return s.msg ? `"${s.msg}"` : "(breakpoint manual)";
  return "";
}

function selectDebugSection(sec) {
  activeSection = sec;
  renderDebugWorkbench();
}

function renderDebugWorkbench() {
  if (!cfgObj || designerWorkspaceMode !== "debug") return;
  updateBreakpointCountUI();
  syncDynamicVisibility();
  const pillsEl = document.getElementById("dbg-sec-pills");
  const listEl = document.getElementById("dbg-step-list");
  if (!pillsEl || !listEl) return;

  const mode = String(cfgObj?.headers?.mode || "none").toLowerCase();
  const showLoop = ["excel", "csv", "txt"].includes(mode) || (cfgObj.loop || []).length > 0 || activeSection === "loop";
  const showErr = (cfgObj.on_error || []).length > 0 || activeSection === "on_error";
  const secs = [
    { id: "setup", label: `[SETUP] (${(cfgObj.setup || []).length})` },
    ...(showLoop ? [{ id: "loop", label: `[LOOP] (${(cfgObj.loop || []).length})` }] : []),
    { id: "end", label: `[END] (${(cfgObj.end || []).length})` },
    ...(showErr ? [{ id: "on_error", label: `[ON_ERROR] (${(cfgObj.on_error || []).length})` }] : []),
    ...Object.keys(cfgObj.subs || {}).map(sn => ({ id: "sub:" + sn, label: `ƒ ${sn} (${(cfgObj.subs[sn] || []).length})` }))
  ];
  const steps = getActiveStepList() || [];
  const disCnt = countDisabledStepsRecursive(steps);
  const hideBtnHtml = (disCnt > 0 || hideDisabledSteps)
    ? `<button class="dbg-sec-pill btn-hide-off ${hideDisabledSteps ? "is-on" : ""}" id="btn-dbg-hide-disabled" style="margin-left:auto;" onclick="toggleHideDisabledSteps()" title="Sembunyikan atau tampilkan langkah yang dinonaktifkan (OFF)">${hideDisabledSteps ? `OFF Hidden (${disCnt})` : `Hide OFF (${disCnt})`}</button>`
    : "";
  pillsEl.innerHTML = secs.map(sc =>
    `<button class="dbg-sec-pill ${activeSection === sc.id ? "active" : ""}" onclick="selectDebugSection('${escJsStr(sc.id)}')">${escAttr(sc.label)}</button>`
  ).join("") + hideBtnHtml;

  listEl.innerHTML = "";
  if (!steps.length) {
    listEl.innerHTML = '<div class="hint" style="padding:20px;text-align:center;">No steps in this section. Switch to <b>Design</b> to add steps.</div>';
    return;
  }

  const renderTree = (arr, prefix, depth) => {
    arr.forEach((s, idx) => {
      if (hideDisabledSteps && s.disabled) return;
      const def = CMD_DEFS.find(d => d.type === s.type) || { cat: "flow", label: s.type };
      const epath = `${prefix}[${idx}]`;
      const isBp = !!s.breakpoint;
      const isMuted = !!s.disabled;
      const isHit = !!currentDebugHitPath && normalizeDebugPathToSection(currentDebugHitPath) === epath;

      const row = document.createElement("div");
      row.dataset.epath = epath;
      row.className = `dbg-row cat-${def.cat}` + (isMuted ? " is-muted" : "") + (isHit ? " is-bp-hit" : "");
      if (depth > 0) row.style.marginLeft = (depth * 18) + "px";

      const bp = document.createElement("button");
      bp.type = "button";
      bp.className = "bp-dot" + (isBp ? " on" : "");
      bp.title = isBp ? "Matikan Breakpoint" : "Pasang Breakpoint di langkah ini";
      bp.onclick = () => { pushUndoSnapshot(); s.breakpoint = !s.breakpoint; renderDebugWorkbench(); onAfterStepChange(); };

      const chk = document.createElement("input");
      chk.type = "checkbox";
      chk.className = "step-active-chk";
      chk.checked = !isMuted;
      chk.title = isMuted ? "Langkah MATI (centang untuk aktifkan)" : "Langkah AKTIF (hapus centang untuk matikan)";
      chk.onchange = () => { pushUndoSnapshot(); s.disabled = !chk.checked; renderDebugWorkbench(); onAfterStepChange(); };

      const tag = document.createElement("span");
      tag.className = "step-tag";
      tag.style.fontSize = "11px";
      tag.textContent = `${idx + 1}. ${def.label}`;

      const sum = document.createElement("span");
      sum.className = "dbg-row-sum";
      sum.textContent = getStepCompactSummary(s);

      const playBtn = document.createElement("button");
      playBtn.type = "button";
      playBtn.className = "btn btn-sm btn-primary dbg-row-play";
      playBtn.style.padding = "3px 8px";
      playBtn.innerHTML = "&#9654;";
      playBtn.title = "Jalankan 1 langkah ini saja &amp; perbarui layar 5250";
      playBtn.onclick = () => playStepInDesigner(s, def.label);

      row.appendChild(bp);
      row.appendChild(chk);
      row.appendChild(tag);
      if (isHit) {
        const hb = document.createElement("span");
        hb.className = "badge warn";
        hb.style.cssText = "font-size:10px;padding:1px 6px;";
        hb.innerHTML = "&#9654; STOP";
        row.appendChild(hb);
      }
      row.appendChild(sum);
      row.appendChild(playBtn);
      listEl.appendChild(row);

      if (s.type === "if") {
        if (s.thenSteps?.length) {
          const lb = document.createElement("div"); lb.className = "dbg-branch-lbl"; lb.style.marginLeft = ((depth + 1) * 18) + "px"; lb.textContent = "THEN:";
          listEl.appendChild(lb);
          renderTree(s.thenSteps, `${epath}.then`, depth + 1);
        }
        if (s.elseSteps?.length) {
          const lb = document.createElement("div"); lb.className = "dbg-branch-lbl"; lb.style.marginLeft = ((depth + 1) * 18) + "px"; lb.textContent = "ELSE:";
          listEl.appendChild(lb);
          renderTree(s.elseSteps, `${epath}.else`, depth + 1);
        }
      } else if ((s.type === "while" || s.type === "do_while") && s.steps?.length) {
        renderTree(s.steps, `${epath}.steps`, depth + 1);
      }
    });
  };
  renderTree(steps, activeSection, 0);
  if (!listEl.childNodes.length && hideDisabledSteps && steps.length) {
    listEl.innerHTML = `<div class="hint" style="padding:20px;text-align:center;">All <b>${steps.length}</b> step(s) in this section are disabled (OFF) and hidden.<div style="margin-top:10px;"><button class="btn btn-sm btn-primary" onclick="toggleHideDisabledSteps()">Show Disabled Steps</button></div></div>`;
  }
}

function renderWorkbenchScreen(lines, tsLabel = "") {
  const box = document.getElementById("wb-screen-box");
  if (!box || !Array.isArray(lines) || !lines.length) return;
  box.textContent = lines.map((ln, i) => `${String(i + 1).padStart(2, "0")} | ${ln}`).join("\n");
  const tEl = document.getElementById("wb-screen-time");
  if (tEl && tsLabel) tEl.textContent = `(Updated ${tsLabel})`;
}


let wbZoomSteps = 0, wbStepsHidden = false, wbBottomHidden = false;

function applyWbScreenZoom(stepVal, persist = true) {
  wbZoomSteps = Math.max(-3, Math.min(10, Number(stepVal) || 0));
  const px = Math.max(9, Math.min(24, 12 + wbZoomSteps));
  const box = document.getElementById("wb-screen-box");
  if (box) box.style.setProperty("--wb-font", px + "px");
  const lbl = document.getElementById("wb-zoom-lbl");
  if (lbl) lbl.textContent = Math.round((px / 12) * 100) + "%";
  if (persist) saveLayoutPrefs({ wbZoomStep: wbZoomSteps });
}
function adjustWbScreenZoom(delta) {
  applyWbScreenZoom(wbZoomSteps + delta, true);
}
function fitWbScreen24Rows() {
  const box = document.getElementById("wb-screen-box");
  const rightPane = document.getElementById("dbg-wb-right-pane");
  if (!box) return;
  const px = Math.max(9, Math.min(24, 12 + wbZoomSteps));
  const neededH = Math.ceil(24 * px * 1.32 + 26);
  const maxAvail = rightPane ? Math.max(240, Math.round(rightPane.getBoundingClientRect().height - (wbBottomHidden ? 46 : 90))) : neededH;
  const finalH = Math.min(neededH, maxAvail);
  box.style.height = finalH + "px";
  saveLayoutPrefs({ wbScrH: finalH });
}
function _syncWbLayoutButtons() {
  const isMax = wbStepsHidden && wbBottomHidden;
  const bMax = document.getElementById("btn-wb-max-screen");
  const bSt = document.getElementById("btn-wb-tog-steps");
  const bBot = document.getElementById("btn-wb-tog-bottom");
  const box = document.getElementById("wb-screen-box");
  const rzV = document.getElementById("resizer-wb-v");
  if (bMax) bMax.textContent = isMax ? "Restore Split View" : "Maximize Screen";
  if (bSt) bSt.textContent = wbStepsHidden ? "Show Steps Pane" : "Hide Steps Pane";
  if (bBot) bBot.textContent = wbBottomHidden ? "Show Watch & Log" : "Hide Watch & Log";
  if (box) box.classList.toggle("is-full-height", wbBottomHidden);
  if (rzV) rzV.style.display = wbBottomHidden ? "none" : "flex";
}
function toggleWbStepsPane() {
  wbStepsHidden = !wbStepsHidden;
  const lp = document.getElementById("dbg-wb-left-pane");
  const rz = document.getElementById("resizer-dbg");
  if (lp) lp.style.display = wbStepsHidden ? "none" : "flex";
  if (rz) rz.style.display = wbStepsHidden ? "none" : "flex";
  _syncWbLayoutButtons();
}
function toggleWbBottomPane() {
  wbBottomHidden = !wbBottomHidden;
  const bw = document.getElementById("wb-bottom-wrap");
  if (bw) bw.style.display = wbBottomHidden ? "none" : "flex";
  _syncWbLayoutButtons();
}
function toggleWbScreenMaximize() {
  const isMax = wbStepsHidden && wbBottomHidden;
  wbStepsHidden = !isMax;
  wbBottomHidden = !isMax;
  const lp = document.getElementById("dbg-wb-left-pane");
  const rz = document.getElementById("resizer-dbg");
  const bw = document.getElementById("wb-bottom-wrap");
  if (lp) lp.style.display = wbStepsHidden ? "none" : "flex";
  if (rz) rz.style.display = wbStepsHidden ? "none" : "flex";
  if (bw) bw.style.display = wbBottomHidden ? "none" : "flex";
  _syncWbLayoutButtons();
}

async function manualRefreshDebugScreen(silent = false) {
  const sess = (document.getElementById("dbg-session-sel")?.value || document.getElementById("pick-session")?.value || "A").toUpperCase();
  const res = await api("/api/pcomm/screen", { session: sess, emulator: getActiveEmulatorPref() });
  if (res.status !== "OK") { if (!silent) toast(res.msg || "Gagal tarik layar.", true); return; }
  renderWorkbenchScreen(res.lines || [], new Date().toTimeString().slice(0, 8));
  if (!silent) {
    const bk = res.backend ? ` [${res.backend}]` : "";
    toast(`Layar Sesi ${sess}${bk} diperbarui.`);
  }
}

function switchWbBottomTab(tab, btn) {
  wbBottomTab = tab;
  document.getElementById("wb-tab-vars")?.classList.toggle("active", tab === "vars");
  document.getElementById("wb-tab-log")?.classList.toggle("active", tab === "log");
  document.getElementById("wb-pane-vars").style.display = tab === "vars" ? "block" : "none";
  document.getElementById("wb-pane-log").style.display = tab === "log" ? "block" : "none";
  document.getElementById("wb-var-filter").style.display = tab === "vars" ? "block" : "none";
}

function updateWorkbenchVarsFromObject(newMap) {
  if (!newMap || typeof newMap !== "object") return;
  const changed = new Set();
  for (const [k, v] of Object.entries(newMap)) {
    if (String(wbPrevVarsMap[k] ?? "") !== String(v ?? "")) changed.add(k);
  }
  wbPrevVarsMap = Object.assign({}, newMap);
  wbVarsMap = newMap;
  wbChangedKeys = changed;
  const cntEl = document.getElementById("wb-var-count");
  if (cntEl) cntEl.textContent = String(Object.keys(wbVarsMap).length);
  renderWorkbenchVars();
  syncAllButtonStates();
}

async function refreshWorkbenchVarsFromApi() {
  const r = await api("/api/debug/vars");
  if (r.status === "OK") updateWorkbenchVarsFromObject(r.vars || {});
}

function renderWorkbenchVars() {
  const wrap = document.getElementById("wb-pane-vars");
  if (!wrap) return;
  const q = (document.getElementById("wb-var-filter")?.value || "").trim().toLowerCase();
  const keys = Object.keys(wbVarsMap).filter(k => !q || k.toLowerCase().includes(q) || String(wbVarsMap[k] ?? "").toLowerCase().includes(q));
  if (!keys.length) {
    wrap.innerHTML = '<div class="hint" style="padding:12px;text-align:center;">Belum ada variabel (mulai Debug untuk memantau nilai variabel secara live).</div>';
    return;
  }
  wrap.innerHTML = `<table style="width:100%;border-collapse:collapse;font-family:Consolas,monospace;font-size:11.5px;">
    <thead><tr>
      <th style="text-align:left;padding:5px 7px;border-bottom:1px solid var(--border);color:var(--muted);width:170px;">Variable</th>
      <th style="text-align:left;padding:5px 7px;border-bottom:1px solid var(--border);color:var(--muted);">Current Value</th>
    </tr></thead><tbody>` +
    keys.map(k => {
      const chg = wbChangedKeys.has(k);
      return `<tr class="${chg ? "dbg-var-changed" : ""}">
        <td style="padding:4px 7px;border-bottom:1px solid var(--border-soft);color:#7dd3fc;">[${escAttr(k)}]${chg ? " &#9733;" : ""}</td>
        <td style="padding:4px 7px;border-bottom:1px solid var(--border-soft);word-break:break-all;">${escAttr(String(wbVarsMap[k] ?? ""))}</td>
      </tr>`;
    }).join("") + `</tbody></table>`;
}

function switchRunSubTab(sub, btn) {
  activeRunSubTab = sub;
  ["single", "multijob", "scheduler"].forEach(k => {
    document.getElementById("rsub-btn-" + k)?.classList.toggle("active", k === sub);
    document.getElementById("run-sub-" + k)?.classList.toggle("active", k === sub);
  });
  if (sub === "multijob") { ensureMultiJobInit(); }
  if (sub === "scheduler") { loadSchedulesUI(); }
}

function switchMonSubTab(sub, btn) {
  activeMonSubTab = sub;
  ["live", "history"].forEach(k => {
    document.getElementById("msub-btn-" + k)?.classList.toggle("active", k === sub);
    document.getElementById("mon-sub-" + k)?.classList.toggle("active", k === sub);
  });
  if (sub === "live") refreshMonitorOverview();
  if (sub === "history") loadRunHistoryUI();
}

function switchAssetSubTab(sub, btn) {
  activeAssetSubTab = sub;
  ["credentials", "rules", "email"].forEach(k => {
    document.getElementById("asub-btn-" + k)?.classList.toggle("active", k === sub);
    document.getElementById("asset-sub-" + k)?.classList.toggle("active", k === sub);
  });
  if (sub === "credentials") loadAuthVault();
  if (sub === "rules") loadRulesList();
  if (sub === "email") loadMailProfilesUI();
}

async function switchTab(name, btn) {
  if (name === "runner") name = "run";
  if (activeMainTab === "designer" && !manualEditorDirty) await syncCodePreviewNow();
  activeMainTab = name;
  document.querySelectorAll(".view").forEach(v => v.classList.remove("active"));
  document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
  document.getElementById("view-" + name)?.classList.add("active");
  const targetBtn = btn || document.getElementById("tab-btn-" + name);
  if (targetBtn) targetBtn.classList.add("active");
  syncDynamicVisibility();
  if (name === "designer") { renderSubList(); }
  if (name === "run") {
    await refreshConfigList();
    updateTargetPathHint();
    if (activeRunSubTab === "multijob") ensureMultiJobInit();
    if (activeRunSubTab === "scheduler") loadSchedulesUI();
  }
  if (name === "monitor") {
    refreshMonitorOverview();
    if (activeMonSubTab === "history") loadRunHistoryUI();
  }
  if (name === "assets") {
    if (activeAssetSubTab === "rules") loadRulesList();
    else if (activeAssetSubTab === "email") loadMailProfilesUI();
    else loadAuthVault();
  }
}
function switchRightPane(name, btn) {
  document.getElementById("pane-picker").style.display = name === "picker" ? "flex" : "none";
  document.getElementById("pane-preview").style.display = name === "preview" ? "flex" : "none";
  document.querySelectorAll(".right-tab").forEach(b => { b.style.color = "var(--muted)"; b.style.borderBottom = "none"; b.style.background = "transparent"; });
  if (btn) { btn.style.color = "var(--accent)"; btn.style.borderBottom = "2px solid var(--accent)"; btn.style.background = "var(--surface)"; }
  if (name === "preview" && !manualEditorDirty) onAfterStepChange(true);
}

window.addEventListener("keydown", (e) => {
  if (activeMainTab === "designer" && designerWorkspaceMode === "debug") {
    if (e.key === "F5") {
      const b = document.getElementById("btn-wb-continue");
      if (b && !b.disabled) { e.preventDefault(); sendDebugAction("continue"); return; }
    } else if (e.key === "F10") {
      const b = document.getElementById("btn-wb-step");
      if (b && !b.disabled) { e.preventDefault(); sendDebugAction("step"); return; }
    }
  }
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z" && !e.shiftKey && activeMainTab === "designer") {
    if (!["INPUT", "TEXTAREA"].includes(document.activeElement?.tagName)) { e.preventDefault(); undoDesigner(); }
  } else if (((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "y") || ((e.ctrlKey || e.metaKey) && e.shiftKey && e.key.toLowerCase() === "z")) {
    if (activeMainTab === "designer" && !["INPUT", "TEXTAREA"].includes(document.activeElement?.tagName)) { e.preventDefault(); redoDesigner(); }
  } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") {
    e.preventDefault();
    if (document.getElementById("snippet-edit-modal").style.display === "flex") submitSaveSnippet();
    else if (activeMainTab === "designer") saveModuleToDisk();
    else if (activeMainTab === "assets") {
      if (activeAssetSubTab === "rules") saveRuleFile();
      else saveAuthMeta();
    }
  }
});

/* ==================== PALETTE, SNIPPETS, SUBS, AUTH & PICKER ==================== */
function addSubroutine() {
  const nm = prompt("Nama Sub-Routine baru (tanpa spasi):"); if (!nm) return;
  const clean = nm.trim().toUpperCase().replace(/[^A-Za-z0-9_]+/g, "_"); if (!clean) return;
  pushUndoSnapshot();
  cfgObj.subs[clean] = cfgObj.subs[clean] || [];
  renderSubList(); selectSection("sub:" + clean); onAfterStepChange();
}
function deleteSub(name) {
  if (!confirm(`Hapus [SUB: ${name}]?`)) return;
  pushUndoSnapshot();
  delete cfgObj.subs[name];
  if (activeSection === "sub:" + name) activeSection = "header";
  renderSubList(); renderEditor(); onAfterStepChange();
}

let paletteCatFilter = "all", sidebarActionCat = "all";
const CAT_BADGE_LABELS = { input: "INPUT", read: "READ", flow: "LOGIC", out: "DATA / OUT", ui: "LOGIC" };

function filterUnifiedActions(query, cat) {
  const q = String(query || "").trim().toLowerCase();
  return UNIFIED_ACTIONS.filter(a => {
    if (cat && cat !== "all" && a.cat !== cat) return false;
    if (!q) return true;
    const hay = `${a.title} ${a.id} ${a.defaultType} ${(a.modes || []).join(" ")} ${a.desc} ${a.kw || ""}`.toLowerCase();
    return q.split(/\s+/).every(tok => hay.includes(tok));
  });
}

function filterCmdDefs(query, cat) {
  const q = String(query || "").trim().toLowerCase();
  return CMD_DEFS.filter(d => {
    if (cat && cat !== "all" && d.cat !== cat) return false;
    if (!q) return true;
    const title = (typeof CMD_TITLES !== "undefined" && CMD_TITLES[d.type]) ? CMD_TITLES[d.type].toLowerCase() : "";
    return d.label.toLowerCase().includes(q) || d.type.toLowerCase().includes(q) || d.desc.toLowerCase().includes(q) || title.includes(q);
  });
}

let paletteSelIdx = 0;

function suppressBrowserAutofill(el) {
  if (!el || (el.tagName !== "INPUT" && el.tagName !== "TEXTAREA")) return;
  const typ = String(el.type || "text").toLowerCase();
  if (typ === "radio" || typ === "checkbox" || typ === "file" || typ === "hidden" || typ === "button" || typ === "submit") return;
  el.setAttribute("autocomplete", typ === "password" ? "new-password" : "off");
  el.setAttribute("autocorrect", "off");
  el.setAttribute("autocapitalize", "off");
  el.setAttribute("spellcheck", "false");
  el.setAttribute("aria-autocomplete", "none");
  el.setAttribute("data-lpignore", "true");
  el.setAttribute("data-1p-ignore", "true");
  el.setAttribute("data-form-type", "other");
  if (typ === "text" || typ === "search") {
    el.setAttribute("name", "rpa_q_" + Date.now() + "_" + Math.random().toString(36).slice(2, 6));
  }
}
document.addEventListener("focusin", (e) => suppressBrowserAutofill(e.target), true);

function setPaletteCat(cat) {
  paletteCatFilter = cat || "all";
  document.querySelectorAll("#palette-cat-pills .pal-pill").forEach(b => b.classList.toggle("active", b.dataset.cat === paletteCatFilter));
  renderPaletteItems(true);
}
function setPaletteSelIdx(idx) {
  const cards = document.querySelectorAll("#palette-grid .pal-card");
  if (!cards.length) return;
  paletteSelIdx = Math.max(0, Math.min(idx, cards.length - 1));
  cards.forEach((c, i) => c.classList.toggle("is-active", i === paletteSelIdx));
}
function onPaletteSearchKey(ev) {
  const q = document.getElementById("palette-search")?.value || "";
  const list = filterUnifiedActions(q, paletteCatFilter);
  if (ev.key === "Escape") {
    ev.preventDefault();
    ev.stopPropagation();
    closeModal("palette-modal");
    return;
  }
  if (!list.length) return;
  if (ev.key === "Enter") {
    ev.preventDefault();
    ev.stopPropagation();
    const chosen = list[Math.max(0, Math.min(paletteSelIdx, list.length - 1))];
    if (chosen) addUnifiedActionFromPalette(chosen.id, q);
    return;
  }
  const grid = document.getElementById("palette-grid");
  const cols = grid ? Math.max(1, getComputedStyle(grid).gridTemplateColumns.split(" ").filter(Boolean).length) : 3;
  let next = paletteSelIdx;
  if (ev.key === "ArrowRight") next = (paletteSelIdx + 1) % list.length;
  else if (ev.key === "ArrowLeft") next = (paletteSelIdx - 1 + list.length) % list.length;
  else if (ev.key === "ArrowDown") next = Math.min(list.length - 1, paletteSelIdx + cols);
  else if (ev.key === "ArrowUp") next = Math.max(0, paletteSelIdx - cols);
  else return;
  ev.preventDefault();
  setPaletteSelIdx(next);
  const activeCard = grid?.querySelector(".pal-card.is-active");
  if (activeCard) activeCard.scrollIntoView({ block: "nearest" });
}
function openPalette(targetList) {
  paletteTargetList = targetList || getEffectiveTargetList();
  if (!paletteTargetList) { toast("Pilih [SETUP], [LOOP], [END], atau [SUB] dulu.", true); return; }
  paletteCatFilter = "all";
  paletteSelIdx = 0;
  document.querySelectorAll("#palette-cat-pills .pal-pill").forEach(b => b.classList.toggle("active", b.dataset.cat === "all"));
  const ps = document.getElementById("palette-search");
  if (ps) {
    ps.value = "";
    suppressBrowserAutofill(ps);
  }
  renderPaletteItems(true);
  openModal("palette-modal");
  setTimeout(() => { if (ps) { suppressBrowserAutofill(ps); ps.focus(); } }, 40);
}
function renderPaletteItems(resetIdx = false) {
  const q = document.getElementById("palette-search")?.value || "";
  const filtered = filterUnifiedActions(q, paletteCatFilter);
  const badge = document.getElementById("palette-count-badge");
  if (badge) badge.textContent = `${filtered.length} / ${UNIFIED_ACTIONS.length} core actions`;
  const grid = document.getElementById("palette-grid");
  if (!grid) return;
  if (!filtered.length) { paletteSelIdx = 0; grid.innerHTML = '<div style="grid-column:1/-1;text-align:center;color:var(--muted);padding:20px;">Fungsi aksi tidak ditemukan.</div>'; return; }
  if (resetIdx || paletteSelIdx >= filtered.length || paletteSelIdx < 0) paletteSelIdx = 0;
  grid.innerHTML = filtered.map((a, idx) => {
    const cTag = CAT_BADGE_LABELS[a.cat] || a.cat.toUpperCase();
    const modeChips = (a.modes || []).map(m => `<span class="pal-mode-chip">${escAttr(m)}</span>`).join("");
    return `<div class="pal-card${idx === paletteSelIdx ? " is-active" : ""}" onmouseenter="setPaletteSelIdx(${idx})" onclick="addUnifiedActionFromPalette('${escAttr(a.id)}')" title="${escAttr(a.desc)}"><div class="pal-card-top"><span class="pal-card-cmd">${escAttr(a.title)}</span><span class="pal-cat-tag cat-${escAttr(a.cat)}">${cTag}</span></div><div class="pal-card-desc">${escAttr(a.desc)}</div><div class="pal-modes-row">${modeChips}</div></div>`;
  }).join("");
}
function addUnifiedActionFromPalette(actionId, hintQuery = "") {
  const a = UNIFIED_ACTIONS.find(x => x.id === actionId);
  if (!a) return;
  const q = String(hintQuery || document.getElementById("palette-search")?.value || "").toLowerCase();
  let chosenType = a.defaultType;
  let extraPatch = null;
  if (a.id === "input") {
    if (q.includes("subfile") || q.includes("fill_row") || q.includes("scroll")) chosenType = "fill_row";
    else if (q.includes("coord") || q.includes("fill_at")) chosenType = "fill_at";
    else if (q.includes("type_at")) chosenType = "type_at";
    else if (q.includes("cursor") || q === "type") chosenType = "type";
  } else if (a.id === "cursor") {
    if (q.includes("text") || q.includes("cursor_text")) chosenType = "cursor_text";
    else if (q.includes("coord") || q.includes("cursor_at")) chosenType = "cursor_at";
  } else if (a.id === "read_screen") {
    if (q.includes("subfile")) chosenType = "read_subfile";
    else if (q.includes("24") || q.includes("line24")) { chosenType = "read"; extraPatch = { var: "VLINE24", row: "24", col: "1", len: "80" }; }
    else if (q.includes("coord")) chosenType = "read";
  } else if (a.id === "wait") {
    if (q.includes("disappear") || q.includes("hilang")) { chosenType = "wait_text"; extraPatch = { mode: "disappear" }; }
    else if (q.includes("oia") || q.includes("ready")) chosenType = "wait_ready";
    else if (q.includes("sleep") || q.includes("delay") || q.includes("jeda")) chosenType = "sleep";
  } else if (a.id === "capture" && q.includes("err")) chosenType = "snap_err";
  else if (a.id === "save_data" && (q.includes("img") || q.includes("gambar") || q.includes("image"))) chosenType = "save_img";
  else if (a.id === "mail_zip" && q.includes("zip") && !q.includes("mail")) chosenType = "zip_files";
  else if (a.id === "flow_ctrl") {
    if (q.includes("stop") || q.includes("henti")) chosenType = "stop";
    else if (q.includes("break")) chosenType = "break";
    else if (q.includes("pause") || q.includes("jeda")) chosenType = "pause";
    else if (q.includes("close") || q.includes("tutup")) chosenType = "close_session";
  } else if (a.id === "dialog") {
    if (q.includes("input") || q.includes("ketik")) { chosenType = "ask"; extraPatch = { input: "yes", var: "INPUT_OP", msg: "Masukkan nilai:" }; }
    else if (q.includes("ask") || q.includes("choice") || q.includes("pilihan")) chosenType = "ask";
  }
  addStepFromPalette(chosenType, extraPatch);
}

function setSidebarActionCat(cat) {
  sidebarActionCat = cat || "all";
  document.querySelectorAll("#sb-act-pills .sb-act-pill").forEach(b => b.classList.toggle("active", b.dataset.cat === sidebarActionCat));
  renderSidebarActions();
}
function renderSidebarActions() {
  const wrap = document.getElementById("sb-action-list");
  if (!wrap) return;
  const q = document.getElementById("sb-action-search")?.value || "";
  const filtered = filterCmdDefs(q, sidebarActionCat);
  const cnt = document.getElementById("sb-act-count");
  if (cnt) cnt.textContent = String(filtered.length);
  if (!filtered.length) {
    wrap.innerHTML = '<div style="font-size:11px;color:var(--muted);text-align:center;padding:12px 4px;">No matching action.</div>';
    return;
  }
  wrap.innerHTML = filtered.map(d => {
    const shortTitle = (typeof CMD_TITLES !== "undefined" && CMD_TITLES[d.type]) ? CMD_TITLES[d.type] : d.type;
    return `<button type="button" class="sb-act-item" onclick="addStepFromSidebarAction('${d.type}')" title="${escAttr(d.label + ' — ' + d.desc)}"><span class="sb-act-dot cat-${escAttr(d.cat)}"></span><span class="sb-act-cmd">${escAttr(d.label)}</span><span class="sb-act-sub">${escAttr(shortTitle)}</span></button>`;
  }).join("");
}
function onSidebarActionSearchKey(ev) {
  if (ev.key === "Enter") {
    const q = document.getElementById("sb-action-search")?.value || "";
    const list = filterCmdDefs(q, sidebarActionCat);
    if (list.length) { ev.preventDefault(); addStepFromSidebarAction(list[0].type); }
  }
}
function addStepFromSidebarAction(type) {
  let target = getEffectiveTargetList();
  if (!target) {
    const fallbackSec = (cfgObj?.headers?.mode && cfgObj.headers.mode !== "none") ? "loop" : "setup";
    selectSection(fallbackSec);
    target = getEffectiveTargetList();
  }
  if (!target) { toast("Pilih [SETUP], [LOOP], [END], atau [SUB] dulu.", true); return; }
  paletteTargetList = target;
  addStepFromPalette(type);
}

function addStepFromPalette(type, extraPatch = null) {
  const def = CMD_DEFS.find(d => d.type === type);
  if (!def || !paletteTargetList) return;
  const newStep = Object.assign({ type }, JSON.parse(JSON.stringify(def.def)), extraPatch || {});
  if (type === "lookup" && cfgObj?.tables?.length) newStep.table = cfgObj.tables[0].name;
  if (type === "call") { const subs = Object.keys(cfgObj?.subs || {}); if (subs.length) newStep.sub = subs[0]; }
  if (type === "use_auth" && authAliasList.length) newStep.alias = authAliasList[0];
  if (type === "send_email" && mailProfilesCache.length) newStep.profile = cfgObj?.headers?.mail_profile || mailProfilesCache[0].alias;
  pushUndoSnapshot();
  paletteTargetList.push(newStep);
  const guarded = maybeAppendAutoGuard(paletteTargetList, newStep);
  closeModal("palette-modal"); renderEditor(); onAfterStepChange();
  const uMeta = getStepUnifiedMeta(newStep);
  if (guarded) toast(`Langkah '${uMeta.badge}' + Auto-Guard IF otomatis ditambahkan.`);
  else toast(`Langkah '${uMeta.badge}' ditambahkan.`);
}

async function loadSnippetsFromDisk() { const r = await api("/api/snippets/list"); snippetsCache = r.items || []; renderSnippetList(); }
async function openSnippetModal() {
  if (!getEffectiveTargetList()) { toast("Pilih [SETUP], [LOOP], [END], [ON_ERROR], atau [SUB] dulu.", true); return; }
  document.getElementById("snippet-search").value = "";
  await loadSnippetsFromDisk();
  openModal("snippet-modal");
}
function renderSnippetList() {
  const q = (document.getElementById("snippet-search")?.value || "").trim().toLowerCase();
  const wrap = document.getElementById("snippet-list-wrap");
  const filtered = snippetsCache.filter(sn => !q || sn.name.toLowerCase().includes(q) || sn.desc.toLowerCase().includes(q) || sn.code.toLowerCase().includes(q));
  if (!filtered.length) { wrap.innerHTML = '<div style="text-align:center;color:var(--muted);padding:20px;">Tidak ada snippet yang cocok.</div>'; return; }
  wrap.innerHTML = filtered.map((sn) => {
    const idx = snippetsCache.indexOf(sn);
    return `<div style="background:#0d1526;border:1px solid var(--border);border-radius:7px;padding:9px;margin-top:7px;">
      <div class="row" style="justify-content:space-between;flex-wrap:wrap;">
        <div><b>${escAttr(sn.name)}</b> <span style="color:var(--muted);font-size:11.5px;">— ${escAttr(sn.desc)}</span></div>
        <div class="row" style="gap:5px;"><button class="btn btn-sm btn-primary" onclick="insertSnippetByIndex(${idx})" title="Sisipkan snippet ini ke section aktif">Insert</button><button class="btn btn-sm btn-blue" onclick="openSnippetEditorModal(${idx})" title="Ubah isi snippet ini">Edit</button><button class="btn btn-sm btn-danger" onclick="deleteSnippetByIndex(${idx})" title="Hapus snippet ini dari disk">Delete</button></div>
      </div>
      <div style="margin-top:6px;background:#070b14;border:1px solid #1e293b;border-radius:5px;padding:6px 8px;font-family:Consolas,monospace;font-size:11px;color:#cbd5e1;max-height:110px;overflow:auto;white-space:pre;">${escAttr(sn.code)}</div>
    </div>`;
  }).join("");
}
async function insertSnippetByIndex(idx) {
  const sn = snippetsCache[idx], target = getEffectiveTargetList(); if (!sn || !target) return;
  if (!authAliasList.length) await refreshAuthAliases(false);
  const parsed = await api("/api/configs/parse_text", { text: "[SETUP]\n" + sn.code });
  const steps = parsed.cfg?.setup || [];
  if (!steps.length) { toast("Kode snippet kosong.", true); return; }
  const reboundAuth = reconcileUseAuthSteps(steps, true);
  pushUndoSnapshot();
  target.push(...steps);
  closeModal("snippet-modal"); renderEditor(); onAfterStepChange();
  toast(reboundAuth ? `Snippet '${sn.name}' disisipkan (profil login otomatis disesuaikan ke '${authAliasList[0]}').` : `Snippet '${sn.name}' disisipkan.`);
}
function openSnippetEditorModal(idx, prefillCode = "", prefillName = "") {
  const isEdit = idx !== null && idx !== undefined && snippetsCache[idx];
  document.getElementById("se-title").textContent = isEdit ? `Edit Snippet: ${snippetsCache[idx].name}` : "New Snippet";
  document.getElementById("se-old-path").value = isEdit ? snippetsCache[idx].path : "";
  document.getElementById("se-name").value = isEdit ? snippetsCache[idx].name : prefillName;
  document.getElementById("se-desc").value = isEdit ? snippetsCache[idx].desc : "";
  document.getElementById("se-code").value = isEdit ? snippetsCache[idx].code : prefillCode;
  openModal("snippet-edit-modal");
  setTimeout(() => document.getElementById("se-name").focus(), 40);
}
async function saveActiveBlockAsSnippet() {
  const target = getEffectiveTargetList();
  if (!target || !target.length) { toast("Blok target masih kosong.", true); return; }
  const ser = await api("/api/configs/serialize", { cfg: { name: "snip", headers: {}, setup: target, loop: [], end: [] } });
  const m = (ser.text || "").match(/\[SETUP\]\n([\s\S]*?)\n\n\[LOOP\]/);
  const code = m ? m[1].trim() : "";
  openSnippetEditorModal(null, code, activeSection.startsWith("sub:") ? activeSection.slice(4) : "Snippet_Kustom");
}
async function submitSaveSnippet() {
  const r = await api("/api/snippets/save", { name: document.getElementById("se-name").value.trim(), desc: document.getElementById("se-desc").value.trim(), code: document.getElementById("se-code").value, old_path: document.getElementById("se-old-path").value });
  if (r.status === "OK") { closeModal("snippet-edit-modal"); toast(`Snippet tersimpan -> ${r.path}`); await loadSnippetsFromDisk(); }
  else toast("GAGAL: " + r.msg, true);
}
async function deleteSnippetByIndex(idx) {
  const sn = snippetsCache[idx]; if (!sn || !confirm(`Hapus '${sn.path}'?`)) return;
  const r = await api("/api/snippets/delete", { path: sn.path });
  if (r.status === "OK") { toast("Snippet dihapus."); await loadSnippetsFromDisk(); } else toast("GAGAL: " + r.msg, true);
}

async function browseHdr(key, type) {
  const payload = { type, title: `Pilih ${key}`, initial_dir: cfgObj.headers[key] };
  if (key === "output_path") { payload.mode = "save"; payload.default_name = "hasil.xlsx"; }
  const res = await api("/api/browse", payload);
  if (res.path) {
    pushUndoSnapshot(); cfgObj.headers[key] = res.path;
    if (key === "source_path" && res.path.toLowerCase().endsWith(".xlsx")) {
      const info = await api("/api/excel/info", { path: res.path });
      if (info.status === "OK") { excelMetaCache = info; excelColsCache = info.columns_by_sheet[info.default_sheet] || []; }
    }
    renderEditor(); syncDynamicVisibility(); if (key === "source_path") loadLiveExcelStrip(false); onAfterStepChange();
  }
}
async function generateExcelTemplateFromDesigner() {
  await syncCodePreviewNow();
  const safe = cleanConfigName(cfgObj?.name) || "template_rpa";
  const r = await api("/api/excel/template", { config_text: getCurrentDesignerConfigText(), default_name: `template_${safe}.xlsx` });
  if (r.status === "OK") toast(`Template Excel dibuat (${r.columns.length} kolom) -> ${r.path}`);
  else if (r.status !== "CANCEL") toast("GAGAL: " + r.msg, true);
}
async function exportPackageZip() {
  await syncCodePreviewNow();
  const safe = cleanConfigName(cfgObj?.name) || "modul";
  const r = await api("/api/package/export", { name: safe, config_text: getCurrentDesignerConfigText() });
  if (r.status === "OK") toast(`Paket .zip tersimpan (${r.files_count} file tabel, auth.enc dikecualikan) -> ${r.path}`);
  else if (r.status !== "CANCEL") toast("GAGAL: " + r.msg, true);
}
async function importPackageZip() {
  const r = await api("/api/package/import", {});
  if (r.status === "OK") { toast(`Paket diimpor (${r.files_count} file tabel).`); await refreshConfigList(r.config_path); if (r.config_path) await loadConfigIntoDesigner(r.config_path, false); }
  else if (r.status !== "CANCEL") toast("GAGAL: " + r.msg, true);
}

function findFieldAt(r, c) {
  for (const f of (screenFields || [])) {
    if (Number(f.row) === r) {
      const c1 = Number(f.col), c2 = c1 + Math.max(1, Number(f.len || 1)) - 1;
      if (c >= c1 && c <= c2) return f;
    }
  }
  return null;
}
function findCandidateAt(r, c) {
  for (const cand of (screenCandidates || [])) {
    if (Number(cand.row) === r) {
      const c1 = Number(cand.col), c2 = c1 + Math.max(1, Number(cand.len || 1)) - 1;
      if (c >= c1 && c <= c2) return cand;
    }
  }
  return null;
}
function highlightHoveredFieldOnScreen() {
  document.querySelectorAll(".s-cell").forEach(el => {
    el.classList.remove("f-hover");
    const r = Number(el.dataset.r), c = Number(el.dataset.c);
    if (hoverFieldIdx !== null && Number(el.dataset.fidx) === hoverFieldIdx) {
      el.classList.add("f-hover");
    } else if (hoveredSlotKey) {
      const cand = findCandidateAt(r, c);
      if (cand && `${cand.dir}#${cand.slot}#${cand.line || 1}` === hoveredSlotKey) {
        el.classList.add("f-hover");
      }
    }
  });
  document.querySelectorAll(".subfill-slot-row").forEach(row => {
    row.classList.toggle("is-hot", !!hoveredSlotKey && row.dataset.slotKey === hoveredSlotKey);
  });
}
function toggleRawFieldList() {
  rawFieldListCollapsed = !rawFieldListCollapsed;
  const el = document.getElementById("raw-field-list");
  if (el) el.style.display = rawFieldListCollapsed ? "none" : "block";
}
function renderRawFieldListPanel() {
  const panel = document.getElementById("raw-field-list-panel");
  const listEl = document.getElementById("raw-field-list");
  const cntEl = document.getElementById("raw-field-count");
  if (!panel || !listEl) return;
  if (!screenFields.length) { panel.style.display = "none"; return; }
  panel.style.display = "block";
  if (cntEl) cntEl.textContent = String(screenFields.length);
  listEl.style.display = rawFieldListCollapsed ? "none" : "block";
  listEl.innerHTML = screenFields.map((f, fi) => {
    const isPass = !!(f.hidden || String(f.type || "").toUpperCase() === "PASS");
    const spec = `${(isPass ? "PASS" : (f.type || "ALPHA")).toUpperCase()}(${f.len})`;
    const rawVal = (f.value || "").trim();
    const valTxt = isPass ? (rawVal ? "****" : "") : rawVal;
    return `<div class="field-list-row" onmouseenter="hoverFieldIdx=${Number(f.idx)};highlightHoveredFieldOnScreen()" onmouseleave="hoverFieldIdx=null;highlightHoveredFieldOnScreen()">
      <span style="font-family:Consolas,monospace;color:#e2e8f0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">
        <b>#${f.idx}</b> R${f.row},C${f.col} <span style="color:#fde68a;">${escAttr(spec)}</span> ${valTxt ? `<span style="color:#94a3b8;">"${escAttr(valTxt)}"</span>` : ""}
      </span>
      <button class="btn btn-sm btn-primary" onclick="insertRawFieldAt(${fi})" title="Buat fill_at langsung ke koordinat field ini">+ FILL_AT</button>
    </div>`;
  }).join("");
}
function insertRawFieldAt(fi) {
  const f = screenFields[fi]; if (!f) return;
  const target = getEffectiveTargetList();
  if (!target) { toast("Pindah dulu ke [SETUP], [LOOP], [END], [ON_ERROR], atau [SUB].", true); return; }
  pushUndoSnapshot();
  const fType = (f.type || "ALPHA").toUpperCase();
  const step = {
    type: "fill_at",
    row: String(f.row), col: String(f.col), value: "",
    spec: `${fType}(${f.len})`,
    field_exit: (fType === "NUM" || fType === "SIGNED") ? "yes" : "no"
  };
  target.push(step);
  const guarded = maybeAppendAutoGuard(target, step);
  renderEditor(); onAfterStepChange();
  toast(`fill_at (R${f.row}, C${f.col}, ${step.spec})${guarded ? " + Auto-Guard IF" : ""} ditambahkan.`);
}
function updateTermCursorStatusLabel() {
  const stLbl = document.getElementById("term-status-lbl");
  if (!stLbl) return;
  const curFld = findFieldAt(termCursorRow, termCursorCol);
  const isPass = !!(curFld && (curFld.hidden || String(curFld.type || "").toUpperCase() === "PASS"));
  stLbl.textContent = `Cursor: R${String(termCursorRow).padStart(2, "0")}, C${String(termCursorCol).padStart(2, "0")}${isPass ? " | [PASS FIELD — MASKED]" : ""}${termRecordMode ? " | ● RECORDING" : ""}`;
  stLbl.style.color = isPass ? "#f472b6" : (termRecordMode ? "#f87171" : "#67e8f9");
}

function setTermVisualCursor(r1, c1) {
  const maxR = Math.max(1, screenLines.length || 24);
  const maxC = Math.max(1, (screenLines[0] || "").length || 80);
  termCursorRow = Math.max(1, Math.min(maxR, Number(r1) || 1));
  termCursorCol = Math.max(1, Math.min(maxC, Number(c1) || 1));
  if (termLastCursorEl) {
    termLastCursorEl.classList.remove("f-cursor");
    termLastCursorEl = null;
  }
  if (pickerInteractMode === "control") {
    const rowEls = termGridCellEls[termCursorRow - 1];
    const cellEl = rowEls ? rowEls[termCursorCol - 1] : null;
    if (cellEl) {
      cellEl.classList.add("f-cursor");
      termLastCursorEl = cellEl;
    }
  }
  updateTermCursorStatusLabel();
}

function patchTerminalSnapshotFast(res) {
  const newLines = res.lines || [];
  if (!newLines.length || termGridCellEls.length !== newLines.length) return false;
  for (let rIdx = 0; rIdx < newLines.length; rIdx++) {
    const rowEls = termGridCellEls[rIdx];
    const nl = newLines[rIdx] || "";
    if (!rowEls || rowEls.length !== nl.length) return false;
    for (let cIdx = 0; cIdx < nl.length; cIdx++) {
      const ch = nl[cIdx];
      const cellEl = rowEls[cIdx];
      const isPass = cellEl.dataset.pass === "1";
      const disp = (isPass && ch !== " ") ? "*" : ch;
      if (cellEl.textContent !== disp) cellEl.textContent = disp;
    }
  }
  screenLines = newLines;
  const oiaBadge = document.getElementById("term-oia-badge");
  if (oiaBadge && res.oia) {
    const rdy = !!res.oia.ready;
    oiaBadge.textContent = rdy ? "OIA READY" : (res.oia.status || "INHIBITED");
    oiaBadge.className = rdy ? "badge" : "badge warn";
  }
  setTermVisualCursor(res.cursor_row || termCursorRow, res.cursor_col || termCursorCol);
  return true;
}

function applyTerminalSnapshot(res, silent = false) {
  if (res.fast && pickerInteractMode === "control" && patchTerminalSnapshotFast(res)) {
    return;
  }
  screenLines = res.lines || [];
  screenFields = res.fields || [];
  screenCandidates = res.candidates || [];
  screenColorRows = Array.isArray(res.color_rows) ? res.color_rows : [];
  if (res.cursor_row) termCursorRow = Number(res.cursor_row);
  if (res.cursor_col) termCursorCol = Number(res.cursor_col);
  if (Array.isArray(res.form_groups)) scannedGroups = res.form_groups;
  const cntEl = document.getElementById("pick-field-count");
  if (cntEl) cntEl.textContent = String(screenFields.length);
  const oiaBadge = document.getElementById("term-oia-badge");
  if (oiaBadge && res.oia) {
    const rdy = !!res.oia.ready;
    oiaBadge.textContent = rdy ? "OIA READY" : (res.oia.status || "INHIBITED");
    oiaBadge.className = rdy ? "badge" : "badge warn";
  }
  updateTermCursorStatusLabel();
  renderScreenGrid();
  renderRawFieldListPanel();
  if (pickerInteractMode === "pick") highlightSelection();
  syncAllButtonStates();
}

async function grabLiveScreen(opts = {}) {
  const sess = (document.getElementById("pick-session")?.value || "A").toUpperCase();
  const emu = getActiveEmulatorPref();
  if (busySessionsSet.has(sess)) { if (!opts.silent) toast(`Session ${sess} sedang dipakai job RPA aktif.`, true); return false; }
  const grid = document.getElementById("screen-grid");
  if (!opts.silent && !screenLines.length) grid.textContent = `Reading 5250 Session ${sess} (PCOMM / IBM ACS)...`;

  if (!opts.scan_all && !opts.label) {
    const res = await api("/api/pcomm/term/connect", { session: sess, want_color: termColorMode, emulator: emu });
    if (res.status !== "OK") { grid.textContent = "ERROR: " + res.msg; if (!opts.silent) toast(res.msg, true); return false; }
    applyTerminalSnapshot(res, opts.silent);
    const bk = res.backend ? ` [${res.backend}]` : "";
    const hBar = document.getElementById("pick-hover-bar");
    if (hBar) {
      hBar.textContent = pickerInteractMode === "control"
        ? `Connected to Session ${sess}${bk} (${res.rows}x${res.cols}). Click screen & type directly, or switch to Pick Mode.`
        : `Terdeteksi ${screenFields.length} kotak field input di Session ${sess}${bk} (${res.rows}x${res.cols}). Blok label lalu klik + SMART FILL, atau pindah ke Control Mode.`;
    }
    if (!opts.silent) toast(`Session ${sess}${bk} (${res.rows}x${res.cols}) loaded (${screenFields.length} input fields).`);
    return true;
  }

  const res = await api("/api/pcomm/screen", {
    session: sess,
    emulator: emu,
    label: opts.label || "",
    row: opts.row || 0,
    col_start: opts.col_start || 0,
    col_end: opts.col_end || 0,
    scan_all: !!opts.scan_all
  });
  if (res.status !== "OK") { grid.textContent = "ERROR: " + res.msg; if (!opts.silent) toast(res.msg, true); return false; }
  applyTerminalSnapshot(res, opts.silent);
  const bk = res.backend ? ` [${res.backend}]` : "";
  if (!opts.silent) toast(`Session ${sess}${bk} (${res.rows}x${res.cols}) captured (${screenFields.length} fields).`);
  return true;
}

function setPickerInteractMode(mode) {
  pickerInteractMode = mode === "control" ? "control" : "pick";
  const isCtrl = pickerInteractMode === "control";
  document.getElementById("btn-pick-mode")?.classList.toggle("active", !isCtrl);
  document.getElementById("btn-ctrl-mode")?.classList.toggle("active", isCtrl);
  document.getElementById("term-keypad")?.classList.toggle("open", isCtrl);
  document.getElementById("screen-grid")?.classList.toggle("ctrl-mode", isCtrl);
  if (!isCtrl && termRecordMode) {
    stopTermRecordCleanly();
    return;
  }
  if (isCtrl) {
    dragStart = null; dragEnd = null;
    if (!screenLines.length) grabLiveScreen({ silent: false });
    else renderScreenGrid();
    setTimeout(() => document.getElementById("screen-grid")?.focus(), 40);
  } else {
    renderScreenGrid();
    highlightSelection();
  }
  syncAllButtonStates();
}

function togglePickerFullscreen() {
  pickerFullscreen = !pickerFullscreen;
  const rd = document.getElementById("right-drawer");
  const btn = document.getElementById("btn-pick-expand");
  if (rd) rd.classList.toggle("picker-fullscreen", pickerFullscreen);
  if (btn) btn.innerHTML = pickerFullscreen ? "&#10005; Restore" : "&#9974; Expand";
}

function toggleF13Row() {
  const r = document.getElementById("term-f13-row");
  if (r) r.style.display = r.style.display === "none" ? "flex" : "none";
}

function onPickSessionChange() {
  termRecLastStep = null; termRecFieldKey = "";
  syncAllButtonStates();
  if (pickerInteractMode === "control") termRefresh(true);
}

function onTermColorToggle() {
  termColorMode = !!document.getElementById("chk-term-color")?.checked;
  if (screenLines.length) termRefresh(true);
}

async function launchWsFromPicker() {
  const wsDef = cfgObj?.headers?.ws_profile || "";
  toast("Launching 5250 emulator profile (.ws / .hod)...");
  const r = await api("/api/pcomm/term/launch_ws", { ws_profile: wsDef, want_color: termColorMode, emulator: getActiveEmulatorPref() });
  if (r.status === "CANCEL") return;
  if (r.status !== "OK") { toast("FAILED LAUNCH: " + (r.msg || ""), true); return; }
  const launched = r.launched_session || r.session || "A";
  const bk = r.backend ? ` [${r.backend}]` : "";
  const pSel = document.getElementById("pick-session");
  if (pSel) {
    if (!Array.from(pSel.options).some(o => o.value === launched)) {
      const o = document.createElement("option"); o.value = launched; o.textContent = `Session ${launched}${bk}`; pSel.appendChild(o);
    }
    pSel.value = launched;
  }
  applyTerminalSnapshot(r, true);
  setPickerInteractMode("control");
  toast(`Emulator${bk} launched & connected to Session ${launched}.`);
}

let termRecSessionSteps = [];

function detectScreenTitleFromLines(lines) {
  if (!Array.isArray(lines) || !lines.length) return "";
  const pickTitle = (ln) => {
    const parts = String(ln || "").trim().split(/\s{2,}/)
      .map(s => s.trim())
      .filter(s => s.length >= 4 && !/^\d{2}[\/\-]\d{2}[\/\-]\d{2,4}$/.test(s) && !/^\d{2}:\d{2}/.test(s) && !/^S\d{4,}$/i.test(s));
    if (parts.length) return parts.sort((a, b) => b.length - a.length)[0];
    return String(ln || "").trim().slice(0, 32).trim();
  };
  return pickTitle(lines[0]) || pickTitle(lines[1]) || "";
}

function syncRecHudBar() {
  const pane = document.getElementById("pane-picker");
  const hud = document.getElementById("rec-hud-bar");
  const badge = document.getElementById("rec-hud-badge");
  const pauseBtn = document.getElementById("btn-rec-pause");
  const fillSel = document.getElementById("rec-fill-mode");
  const markSel = document.getElementById("rec-mark-mode");
  const markAreaBtn = document.getElementById("btn-rec-mark-area");
  const markBanner = document.getElementById("rec-mark-banner");
  const grid = document.getElementById("screen-grid");
  const bindSel = document.getElementById("rec-bind-var-sel");

  if (pane) pane.classList.toggle("rec-active", !!termRecordMode);
  if (hud) hud.classList.toggle("active", !!termRecordMode);
  if (badge) {
    badge.classList.toggle("paused", !!termRecordPaused);
    const lbl = termRecordPaused ? "&#10074;&#10074; PAUSED" : "&#9679; REC";
    badge.innerHTML = `${lbl} (${termRecSessionSteps.length} ${termRecSessionSteps.length === 1 ? "step" : "steps"})`;
  }
  if (pauseBtn) {
    pauseBtn.innerHTML = termRecordPaused ? "&#9654; Resume" : "&#10074;&#10074; Pause";
    pauseBtn.classList.toggle("btn-amber", !!termRecordPaused);
  }
  if (fillSel) fillSel.value = recFillMode || "auto";
  if (markSel) {
    markSel.value = recMarkMode || "off";
    markSel.classList.toggle("rec-mark-active-sel", recMarkMode !== "off");
  }
  if (markAreaBtn) markAreaBtn.classList.toggle("btn-danger", !!recMarkPickActive);
  if (markBanner) markBanner.classList.toggle("open", !!(termRecordMode && recMarkPickActive));
  if (grid) grid.classList.toggle("mark-pick-mode", !!(termRecordMode && recMarkPickActive));

  if (bindSel && termRecordMode) {
    const choices = getVarChoicesForSelect().filter(v => !BUILTIN_VARS.includes(v));
    const opts = ['<option value="">Bind [VAR]...</option>'];
    choices.forEach(v => opts.push(`<option value="${escAttr(v)}">[${escAttr(v)}]</option>`));
    opts.push('<option value="AUTH_USER">[AUTH_USER]</option>');
    opts.push('<option value="AUTH_PASS">[AUTH_PASS]</option>');
    bindSel.innerHTML = opts.join("");
  }
  renderRecLastStepBar();
}

function renderRecLastStepBar() {
  const bar = document.getElementById("rec-last-step-bar");
  if (!bar) return;
  if (!termRecordMode) { bar.classList.remove("open"); bar.innerHTML = ""; return; }
  bar.classList.add("open");
  const target = getEffectiveTargetList() || [];
  let st = termRecLastStep;
  if (!st || !target.includes(st)) {
    for (let i = termRecSessionSteps.length - 1; i >= 0; i--) {
      if (target.includes(termRecSessionSteps[i])) { st = termRecSessionSteps[i]; break; }
    }
  }
  if (!st) {
    bar.innerHTML = `<span style="color:var(--muted);">Siap merekam — klik layar 5250 &amp; ketik. Subfile otomatis jadi <b>fill_row: scroll=auto</b>.</span>`;
    return;
  }
  const uRec = getStepUnifiedMeta(st);
  const summary = `${uRec.badge}: ${uRec.summary}${(uRec.pills || []).length ? " · " + uRec.pills.map(p => p.txt).join(" · ") : ""}`;
  const isFillish = ["fill", "fill_row", "fill_at"].includes(st.type);
  const mkState = String(st.mark || "off").toLowerCase();
  const btns = [];
  if (isFillish) {
    btns.push(`<button class="btn btn-sm ${mkState === "after" ? "btn-danger" : ""}" style="padding:1px 6px;font-size:10px;" onclick="applyMarkToLastRecordedStep('${mkState === "after" ? "off" : "after"}')" title="Pasang/lepas Auto-Mark After pada langkah terakhir">${mkState === "after" ? "&#10003; Mark After" : "+Mark After"}</button>`);
    btns.push(`<button class="btn btn-sm ${mkState === "before_after" ? "btn-danger" : ""}" style="padding:1px 6px;font-size:10px;" onclick="applyMarkToLastRecordedStep('${mkState === "before_after" ? "off" : "before_after"}')" title="Pasang/lepas Auto-Mark Before & After pada langkah terakhir">${mkState === "before_after" ? "&#10003; Mark B/A" : "+Mark B/A"}</button>`);
    if (st.type !== "fill_row" && termRecLastHint && termRecLastHint.row_anchor) {
      btns.push(`<button class="btn btn-sm btn-amber" style="padding:1px 6px;font-size:10px;" onclick="convertLastRecordedStepKind('fill_row')" title="Ubah langkah terakhir menjadi fill_row: dengan Auto-Scroll">&rarr; fill_row</button>`);
    } else if (st.type === "fill_row" && termRecLastHint && termRecLastHint.fallback_label) {
      btns.push(`<button class="btn btn-sm" style="padding:1px 6px;font-size:10px;" onclick="convertLastRecordedStepKind('fill')" title="Ubah langkah terakhir menjadi fill: berbasis label">&rarr; fill</button>`);
    }
    if (st.type === "fill_row") {
      const cols = getVarChoicesForSelect().filter(v => !BUILTIN_VARS.includes(v));
      if (cols.length) {
        const opts = ['<option value="">Bind Match...</option>'].concat(cols.map(v => `<option value="${escAttr(v)}">[${escAttr(v)}]</option>`)).join("");
        btns.push(`<select style="width:106px;padding:1px 4px;font-size:10px;" title="Ubah teks pencarian (match) fill_row terakhir menjadi kolom Excel [VAR]" onchange="bindLastRecordedStepToVar(this.value,'match');this.value='';">${opts}</select>`);
      }
    }
  }
  bar.innerHTML = `<span class="rec-last-code" title="${escAttr(summary)}">Last: ${escHtml(summary)}</span><div class="row" style="gap:4px;flex-wrap:wrap;">${btns.join("")}</div>`;
}

function toggleTermRecordPause() {
  if (!termRecordMode) return;
  termRecordPaused = !termRecordPaused;
  termRecLastStep = null; termRecFieldKey = "";
  if (termRecordPaused) recMarkPickActive = false;
  syncRecHudBar();
  toast(termRecordPaused
    ? "Recorder PAUSED: Anda tetap bisa klik/navigasi layar AS/400 tanpa merekam langkah."
    : "Recorder RESUMED: perekaman langkah kembali aktif.");
  document.getElementById("screen-grid")?.focus();
}

function onRecFillModeChange(val) {
  recFillMode = (val === "force_fill_row") ? "force_fill_row" : "auto";
  toast(recFillMode === "force_fill_row"
    ? "Fill Mode: Force fill_row (semua input di baris teks otomatis jadi fill_row: + scroll=auto)."
    : "Fill Mode: Smart Auto (Form -> fill:, Subfile -> fill_row: + scroll=auto).");
  document.getElementById("screen-grid")?.focus();
}

function onRecMarkModeChange(val) {
  const m = String(val || "off").toLowerCase();
  recMarkMode = (m === "after" || m === "before_after") ? m : "off";
  syncRecHudBar();
  toast(recMarkMode === "off"
    ? "Auto-Mark Recorder: OFF."
    : `Auto-Mark Recorder: ${recMarkMode === "before_after" ? "Before & After" : "After Only"} (otomatis balik ke Off setelah pindah layar).`);
  document.getElementById("screen-grid")?.focus();
}

function toggleRecMarkAreaPick(forceState) {
  if (!termRecordMode) return;
  recMarkPickActive = (typeof forceState === "boolean") ? forceState : !recMarkPickActive;
  if (recMarkPickActive) {
    termRecordPaused = false;
    dragStart = null; dragEnd = null; isDragging = false;
  }
  syncRecHudBar();
  if (recMarkPickActive) {
    toast("Mark Area aktif: drag 1x teks/area di layar 5250 untuk menandai merah (Esc = batal).");
  } else {
    document.getElementById("screen-grid")?.focus();
  }
}

function completeRecMarkAreaDrag() {
  if (!recMarkPickActive || !dragStart || !dragEnd) return;
  const target = getEffectiveTargetList();
  const r1 = Math.min(dragStart.r, dragEnd.r);
  const r2 = Math.max(dragStart.r, dragEnd.r);
  const c1 = Math.min(dragStart.c, dragEnd.c);
  const c2 = Math.max(dragStart.c, dragEnd.c);
  const len = Math.max(1, c2 - c1 + 1);
  const rawTxt = (r1 === r2 && screenLines[r1 - 1]) ? screenLines[r1 - 1].slice(c1 - 1, c2) : "";
  const cleanTxt = rawTxt.replace(/\s+/g, " ").trim();

  recMarkPickActive = false;
  dragStart = null; dragEnd = null;
  if (!target) { syncRecHudBar(); return; }

  pushUndoSnapshot();
  let st;
  if (r1 === r2 && cleanTxt.length >= 2 && /[A-Za-z]{2,}/.test(cleanTxt)) {
    st = { type: "mark", mode: "text", text: cleanTxt, rows: String(r1), occurrence: "1", style: "fill", label: "" };
  } else {
    st = { type: "mark", mode: "coord", row: String(r1), end_row: r2 > r1 ? String(r2) : "", col: String(c1), len: String(len), style: "fill", label: "" };
  }
  target.push(st);
  termRecSessionSteps.push(st);
  termRecLastStep = st;
  termRecFieldKey = "";
  syncRecHudBar();
  renderScreenGrid();
  renderEditor(); onAfterStepChange();
  toast(st.mode === "text"
    ? `Mark Text "${st.text}" ditambahkan! Kembali ke Record Mode.`
    : `Mark Coord (R${r1}, C${c1}, L${len}) ditambahkan! Kembali ke Record Mode.`);
  document.getElementById("screen-grid")?.focus();
}

function quickInsertDumpScreen() {
  const target = getEffectiveTargetList();
  if (!target) { toast("Pilih section [SETUP], [LOOP], [END], atau [SUB] dulu.", true); return; }
  pushUndoSnapshot();
  const st = { type: "dump", path: "" };
  target.push(st);
  if (termRecordMode) { termRecSessionSteps.push(st); termRecLastStep = st; termRecFieldKey = ""; syncRecHudBar(); }
  renderEditor(); onAfterStepChange();
  toast("Added dump: (simpan teks layar 24x80).");
  document.getElementById("screen-grid")?.focus();
}

function findMatchingExcelColForText(rawText) {
  const needle = String(rawText || "").replace(/\s+/g, " ").trim().toLowerCase();
  if (!needle || needle.length < 3) return "";
  const row0 = excelMetaCache?.preview_rows?.[0];
  if (!row0 || typeof row0 !== "object") return "";
  const matches = [];
  for (const [colName, val] of Object.entries(row0)) {
    const cv = String(val ?? "").replace(/\s+/g, " ").trim().toLowerCase();
    if (cv && cv.length >= 3 && (cv === needle || needle.includes(cv))) {
      matches.push({ colName, len: cv.length });
    }
  }
  if (!matches.length) return "";
  matches.sort((a, b) => b.len - a.len);
  return matches[0].colName;
}

function collapseTrailingScrollKeysForFillRow(target) {
  const STD_SCROLL = new Set(["PAGEDOWN", "PAGEUP"]);
  const CUSTOM_PAIRS = {
    F8: ["F8", "F7"], F7: ["F8", "F7"],
    F19: ["F19", "F20"], F20: ["F19", "F20"],
    F22: ["F22", "F23"], F23: ["F22", "F23"],
  };
  let collapsedCount = 0;
  let customPair = null;
  const toRemove = [];

  for (let i = target.length - 1; i >= 0; i--) {
    const st = target[i];
    if (!termRecSessionSteps.includes(st)) break;
    if (st.type === "wait_text" && i > 0) {
      const prev = target[i - 1];
      const pk = prev && prev.type === "press" ? String(prev.key || "").toUpperCase() : "";
      if (termRecSessionSteps.includes(prev) && (STD_SCROLL.has(pk) || CUSTOM_PAIRS[pk])) {
        toRemove.push(st);
        continue;
      }
      break;
    }
    if (st.type === "press") {
      const k = String(st.key || "").toUpperCase();
      if (STD_SCROLL.has(k)) {
        toRemove.push(st);
        collapsedCount++;
        continue;
      }
      if (CUSTOM_PAIRS[k]) {
        if (!customPair) customPair = CUSTOM_PAIRS[k];
        toRemove.push(st);
        collapsedCount++;
        continue;
      }
    }
    break;
  }

  if (collapsedCount > 0) {
    toRemove.forEach(rem => {
      const ti = target.indexOf(rem);
      if (ti >= 0) target.splice(ti, 1);
      const si = termRecSessionSteps.indexOf(rem);
      if (si >= 0) termRecSessionSteps.splice(si, 1);
    });
  }
  return {
    collapsedCount,
    keyDown: customPair ? customPair[0] : "",
    keyUp: customPair ? customPair[1] : "",
  };
}

function applyMarkToLastRecordedStep(mode) {
  const target = getEffectiveTargetList();
  if (!target) return;
  let st = termRecLastStep;
  if (!st || !target.includes(st) || !["fill", "fill_row", "fill_at"].includes(st.type)) {
    for (let i = termRecSessionSteps.length - 1; i >= 0; i--) {
      const cand = termRecSessionSteps[i];
      if (target.includes(cand) && ["fill", "fill_row", "fill_at"].includes(cand.type)) { st = cand; break; }
    }
  }
  if (!st) { toast("Belum ada langkah input terakhir untuk diberi Auto-Mark.", true); return; }
  pushUndoSnapshot();
  st.mark = mode || "off";
  st.mark_target = st.type === "fill_row" ? "row" : "field";
  st.mark_style = st.mark_style || "fill";
  syncRecHudBar();
  renderScreenGrid();
  renderEditor(); onAfterStepChange();
  toast(mode === "off" ? "Auto-Mark dihapus dari langkah terakhir." : `Auto-Mark (${mode === "before_after" ? "Before & After" : "After Only"}) dipasang ke langkah terakhir!`);
  document.getElementById("screen-grid")?.focus();
}

function convertLastRecordedStepKind(targetKind) {
  const target = getEffectiveTargetList();
  if (!target || !termRecLastStep || !target.includes(termRecLastStep)) return;
  const st = termRecLastStep;
  const h = termRecLastHint || {};
  pushUndoSnapshot();
  if (targetKind === "fill_row" && h.row_anchor) {
    const val = st.value || "";
    const mk = st.mark || "off";
    Object.keys(st).forEach(k => delete st[k]);
    Object.assign(st, {
      type: "fill_row", match: h.row_anchor, value: val, col: "",
      dir: h.row_dir || "left", slot: String(h.row_slot || "1"),
      rows: h.row_span || "", spec: h.spec || "", field_exit: h.field_exit || "no", erase: "yes",
      scroll: "auto", max_pages: "50", end: "Bottom", top: "", exact: "no",
      mark: mk, mark_target: "row", mark_style: "fill", save_before: "", save_after: ""
    });
    toast(`Langkah terakhir dikonversi ke fill_row: "${st.match}" | scroll=auto.`);
  } else if (targetKind === "fill" && h.fallback_label) {
    const val = st.value || "";
    const mk = st.mark || "off";
    Object.keys(st).forEach(k => delete st[k]);
    Object.assign(st, {
      type: "fill", label: h.fallback_label, value: val,
      dir: h.fallback_dir || "right", slot: "1", line: "1",
      spec: h.spec || "", field_exit: h.field_exit || "no", erase: "yes", slots: [],
      mark: mk, mark_target: "field", mark_style: "fill"
    });
    toast(`Langkah terakhir dikonversi ke fill: "${st.label}".`);
  }
  syncRecHudBar();
  renderScreenGrid();
  renderEditor(); onAfterStepChange();
  document.getElementById("screen-grid")?.focus();
}

function isListAttachedInStepTree(rootList, candidate) {
  if (!Array.isArray(rootList) || !candidate) return false;
  if (rootList === candidate) return true;
  for (const s of rootList) {
    if (!s) continue;
    if (Array.isArray(s.thenSteps) && isListAttachedInStepTree(s.thenSteps, candidate)) return true;
    if (Array.isArray(s.elseSteps) && isListAttachedInStepTree(s.elseSteps, candidate)) return true;
    if (Array.isArray(s.steps) && isListAttachedInStepTree(s.steps, candidate)) return true;
  }
  return false;
}

function ensureValidRecordTargetSection() {
  if (!cfgObj) return null;
  if (designerWorkspaceMode === "debug") {
    setDesignerWorkspaceMode("design");
  }
  if (stepSearchQuery) {
    stepSearchQuery = "";
    const sInp = document.getElementById("step-search-input");
    if (sInp) sInp.value = "";
  }
  if (activeSection === "header" || activeSection === "tables" || !getActiveStepList()) {
    const prefSec = (cfgObj?.headers?.mode && cfgObj.headers.mode !== "none") ? "loop" : "setup";
    selectSection(prefSec);
  }
  const activeList = getActiveStepList();
  if (activePickerTarget && !isListAttachedInStepTree(activeList, activePickerTarget.listRef)) {
    activePickerTarget = null;
    const lbl = document.getElementById("picker-target-lbl");
    if (lbl) lbl.textContent = "Root Block";
  }
  return getEffectiveTargetList();
}

function scrollRecordedStepIntoView(stepObj = null, flash = false) {
  const scroller = document.querySelector(".canvas-col");
  const area = document.getElementById("editor-area");
  if (!area) return;
  let targetCard = null;
  const activeList = getActiveStepList();
  if (stepObj && Array.isArray(activeList)) {
    const idx = activeList.indexOf(stepObj);
    if (idx >= 0) {
      targetCard = area.querySelector(`.step-card[data-epath="${CSS.escape(`${activeSection}[${idx}]`)}"]`) || null;
    }
  }
  if (!targetCard) {
    const cards = area.querySelectorAll(".step-card");
    if (cards.length) targetCard = cards[cards.length - 1];
  }
  if (targetCard) {
    try { targetCard.scrollIntoView({ block: "nearest", behavior: "auto" }); } catch (e) {}
    if (flash) {
      targetCard.classList.remove("step-rec-flash");
      void targetCard.offsetWidth;
      targetCard.classList.add("step-rec-flash");
      setTimeout(() => targetCard.classList.remove("step-rec-flash"), 1200);
    }
  } else if (scroller) {
    scroller.scrollTop = scroller.scrollHeight;
  }
}

function scheduleRecEditorRefresh(scrollLatest = true, flash = false, stepObj = null) {
  if (termRecRenderRaf) {
    cancelAnimationFrame(termRecRenderRaf);
    termRecRenderRaf = null;
  }
  const runNow = () => {
    termRecRenderRaf = null;
    renderSubList();
    renderEditor();
    if (scrollLatest) scrollRecordedStepIntoView(stepObj || termRecLastStep, flash);
  };
  if (flash || typeof requestAnimationFrame !== "function") {
    runNow();
  } else {
    termRecRenderRaf = requestAnimationFrame(runNow);
  }
}

function flushAndDrainTermQueue(timeoutMs = 6000) {
  if (termTypeTimer) {
    clearTimeout(termTypeTimer);
    termTypeTimer = null;
  }
  if (termTypeBuf) {
    const txt = termTypeBuf;
    termTypeBuf = "";
    enqueueTermAction({ kind: "type", text: txt, row: termCursorRow, col: termCursorCol }, 0);
  }
  if (termActionQueue.length > 0 && !termQueueRunning) {
    pumpTermActionQueue();
  }
  if (!termQueueRunning && termActionQueue.length === 0 && !termTypeTimer) {
    return Promise.resolve();
  }
  return new Promise((resolve) => {
    let done = false;
    const finish = () => {
      if (done) return;
      done = true;
      resolve();
    };
    termQueueDrainResolvers.push(finish);
    setTimeout(finish, timeoutMs);
  });
}

async function stopTermRecordCleanly(opts = {}) {
  await flushAndDrainTermQueue();
  const recordedCount = termRecSessionSteps.length;
  const lastRecStep = termRecLastStep || (recordedCount ? termRecSessionSteps[recordedCount - 1] : null);

  termRecordMode = false;
  termRecordPaused = false;
  recMarkPickActive = false;
  recMarkMode = "off";
  termRecLastStep = null; termRecFieldKey = ""; termRecLastHint = null;

  const btn = document.getElementById("btn-term-record");
  if (btn) {
    btn.classList.remove("rec-on");
    btn.innerHTML = "&#9679; Record";
  }
  if (pickerFullscreen) {
    togglePickerFullscreen();
  }
  if (stepSearchQuery && recordedCount > 0) {
    stepSearchQuery = "";
    const sInp = document.getElementById("step-search-input");
    if (sInp) sInp.value = "";
  }
  if (termRecRenderRaf) {
    cancelAnimationFrame(termRecRenderRaf);
    termRecRenderRaf = null;
  }
  syncRecHudBar();
  renderSubList();
  if (designerWorkspaceMode === "debug") renderDebugWorkbench();
  else renderEditor();
  syncDynamicVisibility();
  updateTargetPathHint();
  renderChips();
  renderScreenGrid();
  if (pickerInteractMode === "pick") highlightSelection();
  syncAllButtonStates();
  if (recordedCount > 0) {
    scrollRecordedStepIntoView(lastRecStep, true);
  }
  if (!opts.silent) {
    toast(`Smart Record Mode OFF (${recordedCount} langkah direkam).`);
  }
  await syncCodePreviewNow();
}

async function toggleTermRecord() {
  if (!termRecordMode) {
    ensureValidRecordTargetSection();
    if (pickerInteractMode !== "control") {
      setPickerInteractMode("control");
    }
    termRecordMode = true;
    termRecordPaused = false;
    recMarkPickActive = false;
    recMarkMode = "off";
    termRecLastStep = null; termRecFieldKey = ""; termRecLastHint = null;
    termRecSessionSteps = [];

    const btn = document.getElementById("btn-term-record");
    if (btn) {
      btn.classList.add("rec-on");
      btn.innerHTML = "&#9632; Stop Rec";
    }
    syncRecHudBar();
    renderEditor();
    if (!screenLines.length) {
      await grabLiveScreen({ silent: true });
    } else {
      renderScreenGrid();
    }
    toast("Clean Smart Record Mode ON: tombol manual dibersihkan, F1-F24 aktif penuh, Subfile otomatis fill_row: + scroll=auto!");
    document.getElementById("screen-grid")?.focus();
  } else {
    await stopTermRecordCleanly();
  }
}

function quickInsertSnapProof() {
  const target = getEffectiveTargetList();
  if (!target) { toast("Pilih section [SETUP], [LOOP], [END], atau [SUB] dulu.", true); return; }
  pushUndoSnapshot();
  const st = { type: "snap", mode: "" };
  target.push(st);
  if (termRecordMode) { termRecSessionSteps.push(st); termRecLastStep = st; termRecFieldKey = ""; syncRecHudBar(); }
  renderSubList();
  renderEditor();
  scrollRecordedStepIntoView(st, true);
  onAfterStepChange(!termRecordMode, { skipGrid: termRecordMode, debounceMs: 400 });
  toast("Added snap: (tangkap bukti layar).");
}

function bindLastRecordedStepToVar(varName, targetField = "value") {
  if (!varName) return;
  const target = getEffectiveTargetList();
  if (!target) return;
  let step = termRecLastStep;
  if (!step || !target.includes(step) || !["fill", "fill_at", "fill_row"].includes(step.type)) {
    for (let i = termRecSessionSteps.length - 1; i >= 0; i--) {
      const cand = termRecSessionSteps[i];
      if (target.includes(cand) && ["fill", "fill_at", "fill_row"].includes(cand.type)) {
        step = cand; break;
      }
    }
  }
  if (!step) { toast("Belum ada langkah ketikan (fill / fill_row / fill_at) terakhir yang bisa di-bind ke variabel.", true); return; }
  pushUndoSnapshot();
  if (targetField === "match" && step.type === "fill_row") {
    step.match = `[${varName}]`;
    toast(`Target pencarian (match) fill_row terakhir diubah menjadi [${varName}]!`);
  } else {
    step.value = `[${varName}]`;
    toast(`Nilai langkah terakhir otomatis diubah menjadi [${varName}]!`);
  }
  syncRecHudBar();
  renderEditor();
  scrollRecordedStepIntoView(step, true);
  onAfterStepChange(!termRecordMode, { skipGrid: termRecordMode, debounceMs: 400 });
  document.getElementById("screen-grid")?.focus();
}

function undoLastRecordedStep() {
  const target = getEffectiveTargetList();
  if (!target || !termRecSessionSteps.length) { toast("Tidak ada langkah rekaman yang bisa dibatalkan.", true); return; }
  const last = termRecSessionSteps.pop();
  const idx = target.indexOf(last);
  if (idx >= 0) {
    pushUndoSnapshot();
    target.splice(idx, 1);
    if (termRecLastStep === last) { termRecLastStep = null; termRecFieldKey = ""; termRecLastHint = null; }
    renderScreenGrid();
    renderSubList();
    renderEditor();
    onAfterStepChange(!termRecordMode, { skipGrid: true, debounceMs: 400 });
    toast("Langkah rekaman terakhir dibatalkan.");
  }
  syncRecHudBar();
  document.getElementById("screen-grid")?.focus();
}

function recordTypedActionFromHint(typedText, hint, forceRecord = false) {
  if (!typedText) return;
  if (!forceRecord && (!termRecordMode || termRecordPaused)) return;
  const target = getEffectiveTargetList() || ensureValidRecordTargetSection();
  if (!target) return;
  const h = hint || { kind: "fill_at", row: termCursorRow, col: termCursorCol, is_pass: false };
  const isPass = !!h.is_pass;
  const fKey = `${h.kind}|${h.label || h.match || ""}|${h.row}|${h.col}`;

  const isSameField = termRecLastStep && target.includes(termRecLastStep) && (
    termRecFieldKey === fKey ||
    (h.kind === "fill_at" && termRecLastStep.type === "fill_at" &&
      Number(h.row) === Number(termRecLastStep.row) &&
      Number(h.col) === Number(termRecLastStep.col) + String(termRecLastStep.value || "").length)
  );

  if (isSameField) {
    if (!isPass) {
      termRecLastStep.value = String(termRecLastStep.value || "") + typedText;
      syncRecHudBar();
      scheduleRecEditorRefresh(true, false, termRecLastStep);
      onAfterStepChange(false, { skipGrid: true, skipChips: true, debounceMs: 450 });
    }
    return;
  }

  pushUndoSnapshot();
  const valToStore = isPass ? "[AUTH_PASS]" : typedText;
  let newStep;
  if (h.kind === "fill_row" && h.match) {
    const scrollMeta = collapseTrailingScrollKeysForFillRow(target);
    const excelMatchCol = findMatchingExcelColForText(h.match);
    const finalMatch = excelMatchCol ? `[${excelMatchCol}]` : h.match;
    newStep = {
      type: "fill_row",
      match: finalMatch,
      value: valToStore,
      col: "",
      dir: h.dir || "left",
      slot: String(h.slot || "1"),
      rows: h.rows || "",
      spec: h.spec || "",
      field_exit: h.field_exit || "no",
      erase: "yes",
      scroll: h.scroll || "auto",
      max_pages: "50",
      end: h.end || "Bottom",
      top: h.top || "",
      exact: "no",
      key_down: scrollMeta.keyDown || "",
      key_up: scrollMeta.keyUp || "",
      mark: recMarkMode || "off",
      mark_target: "row",
      mark_style: "fill",
      save_before: "",
      save_after: "",
    };
    const notes = [];
    if (scrollMeta.collapsedCount > 0) {
      notes.push(`${scrollMeta.collapsedCount} scroll diringkas${scrollMeta.keyDown ? ` (${scrollMeta.keyDown}/${scrollMeta.keyUp})` : ""}`);
    }
    if (excelMatchCol) notes.push(`match auto-bind [${excelMatchCol}]`);
    if (notes.length) toast(`Subfile fill_row: scroll=auto (${notes.join(" · ")})`);
  } else if (h.kind === "fill" && h.label) {
    newStep = {
      type: "fill", label: h.label, value: valToStore,
      dir: h.dir || "right", slot: String(h.slot || "1"), line: String(h.line || "1"),
      spec: h.spec || "", field_exit: h.field_exit || "no", erase: "yes", slots: [],
      mark: recMarkMode || "off", mark_target: "field", mark_style: "fill",
    };
  } else {
    newStep = {
      type: "fill_at", row: String(h.row || termCursorRow), col: String(h.col || termCursorCol),
      value: valToStore, spec: h.spec || "", field_exit: h.field_exit || "no", erase: "yes",
      mark: recMarkMode || "off", mark_target: "field", mark_style: "fill",
    };
  }
  target.push(newStep);
  termRecLastStep = newStep;
  termRecFieldKey = fKey;
  termRecLastHint = h;
  termRecSessionSteps.push(newStep);
  syncRecHudBar();
  renderSubList();
  renderEditor();
  scrollRecordedStepIntoView(newStep, false);
  if (recMarkMode !== "off") renderScreenGrid();
  onAfterStepChange(false, { skipGrid: true, skipChips: true, debounceMs: 450 });
}

function recordKeyAction(keyName, prevScreenTitle = "", forceRecord = false) {
  if (!forceRecord && (!termRecordMode || termRecordPaused)) return;
  const target = getEffectiveTargetList() || ensureValidRecordTargetSection();
  if (!target) return;
  const k = String(keyName || "").toUpperCase();

  // Smart Backspace: koreksi typo langsung pada value step fill yang sedang diketik
  if (k === "BACKSPACE") {
    if (termRecLastStep && target.includes(termRecLastStep) && termRecLastStep.value && termRecLastStep.value !== "[AUTH_PASS]") {
      termRecLastStep.value = String(termRecLastStep.value).slice(0, -1);
      syncRecHudBar();
      scheduleRecEditorRefresh(true, false, termRecLastStep);
      onAfterStepChange(false, { skipGrid: true, skipChips: true, debounceMs: 450 });
    }
    return;
  }

  // Smart Field Exit Merging: gabungkan langsung menjadi Input Mode = Clear + Field Exit pada step fill sebelumnya
  if (k === "FIELDEXIT" && termRecLastStep && target.includes(termRecLastStep) && ["fill", "fill_at", "fill_row"].includes(termRecLastStep.type)) {
    pushUndoSnapshot();
    termRecLastStep.field_exit = "yes";
    termRecLastStep.erase = "yes";
    const mergedStep = termRecLastStep;
    termRecLastStep = null; termRecFieldKey = "";
    syncRecHudBar();
    renderEditor();
    scrollRecordedStepIntoView(mergedStep, false);
    onAfterStepChange(false, { skipGrid: true, skipChips: true, debounceMs: 450 });
    toast("Recorder: Field Exit digabung ke langkah isian sebelumnya (Clear + Field Exit).");
    return;
  }

  const navSkip = new Set(["UP", "DOWN", "LEFT", "RIGHT", "HOME", "END", "TAB", "BACKTAB", "DELETE"]);
  termRecLastStep = null; termRecFieldKey = "";
  if (navSkip.has(k)) return;

  // Smart Repeat Merge: gabungkan penekanan tombol identik berturut-turut (mis. F3 x3 -> press: F3 | repeat=3)
  // Jangan gabung ENTER atau tombol scroll subfile agar collapseTrailingScrollKeysForFillRow tetap akurat 100%!
  const noRepeatMergeKeys = new Set(["ENTER", "PAGEDOWN", "PAGEUP", "F7", "F8", "F19", "F20", "F22", "F23"]);
  const prevStep = target.length ? target[target.length - 1] : null;
  let lastAdded = null;
  if (prevStep && prevStep.type === "press" && String(prevStep.key || "").toUpperCase() === k && !noRepeatMergeKeys.has(k) && !prevStep.wait) {
    pushUndoSnapshot();
    const curRep = Math.max(1, parseInt(String(prevStep.repeat || "1"), 10) || 1);
    prevStep.repeat = String(Math.min(50, curRep + 1));
    lastAdded = prevStep;
  } else {
    pushUndoSnapshot();
    const pressStep = { type: "press", key: k };
    target.push(pressStep);
    termRecSessionSteps.push(pressStep);
    lastAdded = pressStep;
  }

  // Auto-Off Guard untuk Mark HUD saat pindah layar (ENTER / F1-F24) agar tidak kebablasan me-mark layar berikutnya
  const isScreenChangeKey = k === "ENTER" || /^F\d+$/.test(k);
  if (isScreenChangeKey && recMarkMode !== "off") {
    recMarkMode = "off";
    toast("Mark HUD otomatis kembali ke Off setelah pindah layar.");
  }

  // Smart Auto-Wait: jika layar berubah setelah ENTER / F-key / PageUp / PageDown, sisipkan wait_text otomatis!
  const autoWaitOn = !!document.getElementById("chk-rec-autowait")?.checked;
  const isNavKey = isScreenChangeKey || k === "PAGEDOWN" || k === "PAGEUP";
  if (autoWaitOn && isNavKey) {
    const nextTitle = detectScreenTitleFromLines(screenLines);
    if (nextTitle && nextTitle.length >= 4 && nextTitle !== prevScreenTitle) {
      const waitStep = { type: "wait_text", text: nextTitle, timeout: "10s" };
      target.push(waitStep);
      termRecSessionSteps.push(waitStep);
      lastAdded = waitStep;
    }
  }
  syncRecHudBar();
  renderSubList();
  renderEditor();
  scrollRecordedStepIntoView(lastAdded, false);
  onAfterStepChange(false, { skipGrid: true, skipChips: true, debounceMs: 450 });
}

function optimisticTermEchoChar(ch) {
  if (pickerInteractMode !== "control" || !termGridCellEls.length) return;
  const fld = findFieldAt(termCursorRow, termCursorCol);
  if (!fld) return;
  const rowEls = termGridCellEls[termCursorRow - 1];
  const cellEl = rowEls ? rowEls[termCursorCol - 1] : null;
  if (cellEl) {
    const isPass = cellEl.dataset.pass === "1";
    cellEl.textContent = (isPass && ch !== " ") ? "*" : ch;
  }
  const fEnd = Number(fld.col) + Math.max(1, Number(fld.len || 1)) - 1;
  if (termCursorCol < fEnd) {
    setTermVisualCursor(termCursorRow, termCursorCol + 1);
  }
}

function optimisticTermMoveOrEdit(keyName) {
  if (pickerInteractMode !== "control" || !termGridCellEls.length) return;
  const k = String(keyName || "").toUpperCase();
  if (k === "LEFT") setTermVisualCursor(termCursorRow, termCursorCol - 1);
  else if (k === "RIGHT") setTermVisualCursor(termCursorRow, termCursorCol + 1);
  else if (k === "UP") setTermVisualCursor(termCursorRow - 1, termCursorCol);
  else if (k === "DOWN") setTermVisualCursor(termCursorRow + 1, termCursorCol);
  else if (k === "BACKSPACE") {
    const fld = findFieldAt(termCursorRow, Math.max(1, termCursorCol - 1));
    if (fld && termCursorCol > Number(fld.col)) {
      const nc = termCursorCol - 1;
      setTermVisualCursor(termCursorRow, nc);
      const rowEls = termGridCellEls[termCursorRow - 1];
      const cellEl = rowEls ? rowEls[nc - 1] : null;
      if (cellEl) cellEl.textContent = " ";
    }
  }
}

function enqueueTermAction(item, delayMs = 0) {
  // Tangkap state record tepat saat aksi di-enqueue agar tidak pernah hilang bila user langsung menekan Stop
  if ((item.kind === "type" || item.kind === "key") && typeof item.rec !== "boolean") {
    item.rec = !!(termRecordMode && !termRecordPaused);
    item.forceFillRow = !!(item.rec && recFillMode === "force_fill_row");
  }
  if (item.kind === "type") {
    const tail = termActionQueue[termActionQueue.length - 1];
    if (tail && tail.kind === "type" && !!tail.rec === !!item.rec && !!tail.forceFillRow === !!item.forceFillRow) {
      tail.text += item.text;
    } else {
      termActionQueue.push(item);
    }
  } else if (item.kind === "click") {
    const tail = termActionQueue[termActionQueue.length - 1];
    if (tail && tail.kind === "click") {
      tail.row = item.row;
      tail.col = item.col;
    } else {
      termActionQueue.push(item);
    }
  } else {
    termActionQueue.push(item);
  }

  if (termTypeTimer) {
    clearTimeout(termTypeTimer);
    termTypeTimer = null;
  }
  if (termQueueRunning) return;
  if (delayMs > 0) {
    termTypeTimer = setTimeout(() => {
      termTypeTimer = null;
      pumpTermActionQueue();
    }, delayMs);
  } else {
    pumpTermActionQueue();
  }
}

async function pumpTermActionQueue() {
  if (termQueueRunning) return;
  termQueueRunning = true;
  try {
    while (termActionQueue.length > 0) {
      const sess = (document.getElementById("pick-session")?.value || "A").toUpperCase();
      if (busySessionsSet.has(sess)) {
        termActionQueue.length = 0;
        break;
      }
      const item = termActionQueue.shift();
      const recThis = typeof item.rec === "boolean" ? item.rec : !!(termRecordMode && !termRecordPaused);
      const forceFrThis = typeof item.forceFillRow === "boolean" ? item.forceFillRow : !!(recThis && recFillMode === "force_fill_row");
      const isHostHeavy = (
        item.kind === "refresh" ||
        (item.kind === "key" && !TERM_LOCAL_FAST_KEYS.has(String(item.key || "").toUpperCase()))
      );
      if (isHostHeavy) {
        termBusy = true;
        syncAllButtonStates();
      }
      try {
        if (item.kind === "refresh") {
          const r = await api("/api/pcomm/term/action", {
            session: sess, action: "refresh", want_color: termColorMode, emulator: getActiveEmulatorPref()
          });
          if (r.status === "OK") applyTerminalSnapshot(r, !!item.silent);
          else if (!item.silent) toast(r.msg || "Failed to refresh terminal.", true);
        } else if (item.kind === "click") {
          termRecLastStep = null; termRecFieldKey = "";
          const r = await api("/api/pcomm/term/action", {
            session: sess, action: "click", row: item.row, col: item.col,
            want_color: termColorMode, emulator: getActiveEmulatorPref()
          });
          if (r.status === "OK") {
            if (termActionQueue.length === 0 || !r.fast) applyTerminalSnapshot(r, true);
            document.getElementById("screen-grid")?.focus();
          } else toast(r.msg || "Click failed.", true);
        } else if (item.kind === "type") {
          const r = await api("/api/pcomm/term/action", {
            session: sess, action: "type", text: item.text,
            row: item.row, col: item.col,
            want_color: termColorMode,
            record: recThis,
            force_fill_row: forceFrThis,
            emulator: getActiveEmulatorPref()
          });
          if (r.status === "OK") {
            if (termActionQueue.length === 0 || !r.fast) applyTerminalSnapshot(r, true);
            if (recThis) recordTypedActionFromHint(item.text, r.record_hint, true);
          } else {
            toast(r.msg || "Type failed.", true);
            termActionQueue.length = 0;
          }
        } else if (item.kind === "key") {
          const prevTitle = detectScreenTitleFromLines(screenLines);
          const r = await api("/api/pcomm/term/action", {
            session: sess, action: "key", key: item.key,
            want_color: termColorMode, emulator: getActiveEmulatorPref()
          });
          if (r.status === "OK") {
            if (termActionQueue.length === 0 || !r.fast) applyTerminalSnapshot(r, true);
            if (recThis) recordKeyAction(item.key, prevTitle, true);
            document.getElementById("screen-grid")?.focus();
          } else {
            toast(r.msg || "Key failed.", true);
            termActionQueue.length = 0;
          }
        }
      } finally {
        if (isHostHeavy) {
          termBusy = false;
          syncAllButtonStates();
        }
      }
    }
  } finally {
    termQueueRunning = false;
    if (termBusy) {
      termBusy = false;
      syncAllButtonStates();
    }
    if (termActionQueue.length > 0 && !termTypeTimer) {
      pumpTermActionQueue();
    } else if (termActionQueue.length === 0 && !termTypeTimer && termQueueDrainResolvers.length) {
      const resolvers = termQueueDrainResolvers.splice(0, termQueueDrainResolvers.length);
      resolvers.forEach(fn => { try { fn(); } catch (e) {} });
    }
  }
}

async function termRefresh(silent = false) {
  const sess = (document.getElementById("pick-session")?.value || "A").toUpperCase();
  if (busySessionsSet.has(sess)) return;
  enqueueTermAction({ kind: "refresh", silent: !!silent }, 0);
}

async function termClickCell(r1, c1) {
  const sess = (document.getElementById("pick-session")?.value || "A").toUpperCase();
  if (busySessionsSet.has(sess)) return;
  setTermVisualCursor(r1, c1);
  document.getElementById("screen-grid")?.focus();
  enqueueTermAction({ kind: "click", row: r1, col: c1 }, 0);
}

async function termSendKey(keyName) {
  const sess = (document.getElementById("pick-session")?.value || "A").toUpperCase();
  if (busySessionsSet.has(sess)) { toast(`Session ${sess} is busy.`, true); return; }
  if (termTypeBuf) {
    const pending = termTypeBuf;
    termTypeBuf = "";
    enqueueTermAction({ kind: "type", text: pending, row: termCursorRow, col: termCursorCol }, 0);
  }
  optimisticTermMoveOrEdit(keyName);
  enqueueTermAction({ kind: "key", key: keyName }, 0);
}

async function flushTermTypeBuffer() {
  await flushAndDrainTermQueue();
}

function initTerminalKeyboardListener() {
  const grid = document.getElementById("screen-grid");
  if (!grid || grid.dataset.kbWired) return;
  grid.dataset.kbWired = "1";
  grid.addEventListener("paste", (e) => {
    if (pickerInteractMode !== "control") return;
    const clip = (e.clipboardData || window.clipboardData)?.getData("text") || "";
    if (!clip) return;
    e.preventDefault();
    const sess = (document.getElementById("pick-session")?.value || "A").toUpperCase();
    if (busySessionsSet.has(sess)) return;
    const startR = termCursorRow, startC = termCursorCol;
    for (const ch of clip) {
      if (ch !== "\r" && ch !== "\n") optimisticTermEchoChar(ch);
    }
    enqueueTermAction({ kind: "type", text: clip, row: startR, col: startC }, 0);
  });
  grid.addEventListener("keydown", (e) => {
    if (pickerInteractMode !== "control") return;
    if (e.ctrlKey && ["c", "v"].includes(e.key.toLowerCase())) return;
    const fMatch = e.key.match(/^F([1-9]|1[0-2])$/);
    if (fMatch) {
      e.preventDefault();
      const num = parseInt(fMatch[1], 10) + (e.shiftKey ? 12 : 0);
      termSendKey("F" + num);
      return;
    }
    const specialMap = {
      Enter: e.ctrlKey ? "FIELDEXIT" : (e.shiftKey ? "NEWLINE" : "ENTER"),
      Tab: e.shiftKey ? "BACKTAB" : "TAB",
      Backspace: "BACKSPACE",
      Delete: "DELETE",
      Escape: "RESET",
      ArrowUp: "UP", ArrowDown: "DOWN", ArrowLeft: "LEFT", ArrowRight: "RIGHT",
      Home: "HOME", End: "END", PageUp: "PAGEUP", PageDown: "PAGEDOWN"
    };
    if (e.key === "Escape" && recMarkPickActive) {
      e.preventDefault();
      toggleRecMarkAreaPick(false);
      return;
    }
    if (specialMap[e.key]) {
      e.preventDefault();
      termSendKey(specialMap[e.key]);
      return;
    }
    if (e.key.length === 1 && !e.ctrlKey && !e.altKey && !e.metaKey) {
      e.preventDefault();
      const sess = (document.getElementById("pick-session")?.value || "A").toUpperCase();
      if (busySessionsSet.has(sess)) return;
      const startR = termCursorRow, startC = termCursorCol;
      optimisticTermEchoChar(e.key);
      enqueueTermAction({ kind: "type", text: e.key, row: startR, col: startC }, 12);
    }
  });
}

function collectActiveSectionMarkSteps() {
  const list = getActiveStepList() || [];
  const out = [];
  const walk = (arr) => {
    for (const st of (arr || [])) {
      if (!st || st.disabled) continue;
      if (st.type === "mark") {
        if (String(st.mode || "").toLowerCase() === "clear") out.length = 0;
        else out.push(st);
      } else if (["fill", "fill_row", "fill_at"].includes(st.type) && st.mark && String(st.mark).toLowerCase() !== "off") {
        // v22.7: pratinjau kotak merah langsung di layar Picker untuk Auto-Mark fill / fill_row / fill_at
        out.push({ _fromAutoMark: true, step: st });
      }
      if (Array.isArray(st.steps)) walk(st.steps);
      if (Array.isArray(st.thenSteps)) walk(st.thenSteps);
      if (Array.isArray(st.elseSteps)) walk(st.elseSteps);
    }
  };
  walk(list);
  return out;
}

function findFlexMatchesInLine(line, needle, caseSens = false) {
  const cleanLn = String(line || "").replace(/\u0000/g, " ");
  const raw = String(needle || "").replace(/\u0000/g, " ");
  if (!cleanLn || !raw) return [];
  const escRe = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const toks = raw.trim().split(/\s+/).filter(Boolean);
  const patSrc = toks.length >= 2 ? toks.map(escRe).join("[ \\t]+") : escRe(raw);
  const re = new RegExp(patSrc, caseSens ? "g" : "gi");
  const out = [];
  let m;
  while ((m = re.exec(cleanLn)) !== null) {
    if (m[0].length > 0) out.push({ c1: m.index + 1, c2: m.index + m[0].length });
    else re.lastIndex++;
  }
  return out;
}

function resolveMarksForPickerPreview() {
  const steps = collectActiveSectionMarkSteps();
  const cellMap = new Map();
  let matchedCount = 0;
  if (!screenLines.length || !steps.length) return { cellMap, matchedCount, totalSteps: steps.length };

  const totalR = screenLines.length;
  const totalC = Math.max(80, ...screenLines.map(l => l.length));
  const addRect = (r1, r2, c1, len, style, desc) => {
    const rr1 = Math.max(1, Math.min(totalR, Number(r1) || 1));
    const rr2 = Math.max(rr1, Math.min(totalR, Number(r2) || rr1));
    const cc1 = Math.max(1, Math.min(totalC, Number(c1) || 1));
    const cc2 = Math.max(cc1, Math.min(totalC, cc1 + Math.max(1, Number(len) || 1) - 1));
    matchedCount++;
    for (let r = rr1; r <= rr2; r++) {
      for (let c = cc1; c <= cc2; c++) {
        cellMap.set(`${r},${c}`, { style: style || "fill", isStart: c === cc1, isEnd: c === cc2, desc });
      }
    }
  };

  steps.forEach((s, idx) => {
    if (s && s._fromAutoMark && s.step) {
      const as = s.step;
      const stStyle = String(as.mark_style || "fill").toLowerCase();
      const mkTag = as.mark === "before_after" ? " [B/A]" : " [AFTER]";
      if (as.type === "fill_at") {
        const r1 = parseInt(as.row, 10) || 1;
        const c1 = parseInt(as.col, 10) || 1;
        const fld = findFieldAt(r1, c1);
        const ln = fld ? Math.max(1, Number(fld.len || 1)) : Math.max(4, String(as.value || "").length || 8);
        addRect(r1, r1, c1, ln, stStyle, `Auto-Mark #${idx + 1} FILL_AT (R${r1},C${c1})${mkTag}`);
      } else if (as.type === "fill_row") {
        const q = String(as.match || "").trim();
        if (!q || /^\[[A-Za-z0-9_]+\]$/.test(q)) return;
        let rMin = 1, rMax = totalR;
        const rmR = String(as.rows || "").trim().match(/^(\d+)(?:\s*-\s*(\d+))?$/);
        if (rmR) { rMin = Math.max(1, Number(rmR[1])); rMax = Math.min(totalR, Number(rmR[2] || rmR[1])); }
        for (let r = rMin; r <= rMax; r++) {
          const hms = findFlexMatchesInLine(screenLines[r - 1] || "", q, false);
          if (hms.length) {
            if (String(as.mark_target || "row").toLowerCase() === "row") {
              addRect(r, r, 1, totalC, stStyle, `Auto-Mark #${idx + 1} FILL_ROW "${q}" (Full Row)${mkTag}`);
            } else {
              const dW = String(as.dir || "left").toLowerCase();
              const cands = computeLocalCandidatesForSelection({ r, c: hms[0].c1, c2: hms[0].c2 }, dW);
              const hit = cands.find(cd => cd.dir === dW && Number(cd.row) === r && String(cd.slot) === String(parseInt(as.slot, 10) || 1));
              if (hit) addRect(hit.row, hit.row, hit.col, hit.len, stStyle, `Auto-Mark #${idx + 1} FILL_ROW "${q}"${mkTag}`);
              else addRect(r, r, hms[0].c1, hms[0].c2 - hms[0].c1 + 1, stStyle, `Auto-Mark #${idx + 1} FILL_ROW "${q}"${mkTag}`);
            }
            break;
          }
        }
      } else if (as.type === "fill") {
        const lbl = String(as.label || "").trim();
        if (!lbl) return;
        for (let r = 1; r <= totalR; r++) {
          const hms = findFlexMatchesInLine(screenLines[r - 1] || "", lbl, false);
          if (hms.length) {
            const dW = String(as.dir || "right").toLowerCase();
            const cands = computeLocalCandidatesForSelection({ r, c: hms[0].c1, c2: hms[0].c2 }, dW);
            const hit = cands.find(cd => cd.dir === dW && String(cd.slot) === String(parseInt(as.slot, 10) || 1));
            if (hit) addRect(hit.row, hit.row, hit.col, hit.len, stStyle, `Auto-Mark #${idx + 1} FILL "${lbl}"${mkTag}`);
            break;
          }
        }
      }
      return;
    }
    const mm = String(s.mode || "field").toLowerCase();
    const st = String(s.style || "fill").toLowerCase();
    const lblTag = s.label ? ` [${s.label}]` : "";
    if (mm === "coord") {
      const r1 = parseInt(s.row, 10) || 1;
      const r2 = parseInt(s.end_row, 10) || r1;
      const c1 = parseInt(s.col, 10) || 1;
      const ln = parseInt(s.len, 10) || 10;
      addRect(r1, r2, c1, ln, st, `Mark #${idx + 1} COORD (R${r1},C${c1},L${ln})${lblTag}`);
    } else if (mm === "text") {
      const q = String(s.text || "");
      if (!q || /^\[[A-Za-z0-9_]+\]$/.test(q.trim())) return;
      const cs = String(s.case || "no").toLowerCase() === "yes";
      let rMin = 1, rMax = totalR;
      const rm = String(s.rows || "").trim().match(/^(\d+)(?:\s*-\s*(\d+))?$/);
      if (rm) { rMin = Math.max(1, Number(rm[1])); rMax = Math.min(totalR, Number(rm[2] || rm[1])); }
      const hits = [];
      for (let r = rMin; r <= rMax; r++) {
        for (const hm of findFlexMatchesInLine(screenLines[r - 1] || "", q, cs)) {
          hits.push({ r, c: hm.c1, len: hm.c2 - hm.c1 + 1 });
        }
      }
      const occ = String(s.occurrence || "1").toLowerCase();
      let pick = [];
      if (occ === "all") pick = hits;
      else if (occ === "last" && hits.length) pick = [hits[hits.length - 1]];
      else { const k = Math.max(1, parseInt(occ, 10) || 1) - 1; if (hits[k]) pick = [hits[k]]; }
      pick.forEach(h => addRect(h.r, h.r, h.c, h.len, st, `Mark #${idx + 1} TEXT "${q}"${lblTag}`));
    } else if (mm === "field") {
      const tgt = String(s.target || "").trim();
      if (!tgt) return;
      let rMin = 1, rMax = totalR;
      const rmF = String(s.rows || "").trim().match(/^(\d+)(?:\s*-\s*(\d+))?$/);
      if (rmF) { rMin = Math.max(1, Number(rmF[1])); rMax = Math.min(totalR, Number(rmF[2] || rmF[1])); }
      const fieldHits = [];
      for (let r = rMin; r <= rMax; r++) {
        for (const hm of findFlexMatchesInLine(screenLines[r - 1] || "", tgt, false)) {
          fieldHits.push({ r, c: hm.c1, c2: hm.c2 });
        }
      }
      if (!fieldHits.length) return;
      const occF = String(s.occurrence || "1").trim().toLowerCase();
      let foundPos = null;
      if (occF === "last") foundPos = fieldHits[fieldHits.length - 1];
      else { const k = Math.max(1, parseInt(occF, 10) || 1) - 1; foundPos = fieldHits[k] || null; }
      if (!foundPos) return;
      const dWant = String(s.dir || "right").toLowerCase();
      const sWant = String(s.slot || "1").toLowerCase();
      const cands = computeLocalCandidatesForSelection(foundPos, dWant);
      if (!cands.length) return;
      // Ketat 1 arah & 1 baris (tanpa fallback ke arah berlawanan / baris lain)
      const pool = cands.filter(c => c.dir === dWant && (dWant === "below" ? Number(c.row) === foundPos.r + 1 : Number(c.row) === foundPos.r));
      if (!pool.length) return;
      const chosen = sWant === "all" ? pool : pool.filter(c => String(c.slot) === String(parseInt(sWant, 10) || 1));
      chosen.forEach(cd => addRect(cd.row, cd.row, cd.col, cd.len, st, `Mark #${idx + 1} FIELD "${tgt}" (${cd.dir}#${cd.slot})${lblTag}`));
    }
  });
  return { cellMap, matchedCount, totalSteps: steps.length };
}

function renderScreenGrid() {
  const grid = document.getElementById("screen-grid"); grid.innerHTML = "";
  termGridCellEls = [];
  termLastCursorEl = null;
  const showLines = !!document.getElementById("chk-show-underlines")?.checked;
  const showMarks = !!document.getElementById("chk-preview-marks")?.checked;
  const hoverBar = document.getElementById("pick-hover-bar");
  const isCtrl = pickerInteractMode === "control";
  const useCol = termColorMode && screenColorRows.length >= screenLines.length;
  const markPrev = resolveMarksForPickerPreview();
  const mkCntEl = document.getElementById("pick-mark-count");
  if (mkCntEl) mkCntEl.textContent = String(markPrev.totalSteps);

  const frag = document.createDocumentFragment();
  screenLines.forEach((line, rIdx) => {
    const rowDiv = document.createElement("div"); rowDiv.style.whiteSpace = "pre"; rowDiv.style.display = "flex";
    const rnum = document.createElement("span"); rnum.style.color = "#475569"; rnum.style.marginRight = "5px"; rnum.style.minWidth = "17px"; rnum.style.textAlign = "right"; rnum.textContent = String(rIdx + 1).padStart(2, "0"); rowDiv.appendChild(rnum);
    const colRow = useCol ? (screenColorRows[rIdx] || "") : "";
    const rowCells = [];
    for (let cIdx = 0; cIdx < line.length; cIdx++) {
      const r1 = rIdx + 1, c1 = cIdx + 1;
      const fld = findFieldAt(r1, c1);
      const cand = findCandidateAt(r1, c1);
      const sp = document.createElement("span");
      sp.className = "s-cell";
      const isPassFld = !!(fld && (fld.hidden || String(fld.type || "").toUpperCase() === "PASS"));
      if (isPassFld) sp.dataset.pass = "1";
      sp.textContent = (isPassFld && line[cIdx] !== " ") ? "*" : line[cIdx];
      sp.dataset.r = r1;
      sp.dataset.c = c1;
      if (fld) sp.dataset.fidx = String(fld.idx);

      if (useCol && colRow[cIdx]) sp.classList.add("c-" + colRow[cIdx]);
      if (showLines && fld) {
        const ft = (fld.type || "ALPHA").toUpperCase();
        if (isPassFld) sp.classList.add("f-pass");
        else if (ft === "NUM") sp.classList.add("f-num");
        else sp.classList.add("f-alpha");
        if (c1 === Number(fld.col)) sp.classList.add("f-start");
        if (c1 === Number(fld.col) + Math.max(1, Number(fld.len || 1)) - 1) sp.classList.add("f-end");
      }
      const mCell = showMarks ? markPrev.cellMap.get(`${r1},${c1}`) : null;
      if (mCell) {
        if (mCell.style === "underline") sp.classList.add("f-mark-ul");
        else if (mCell.style === "box" || mCell.style === "double" || mCell.style === "arrow") sp.classList.add("f-mark-box");
        else sp.classList.add("f-mark-fill");
        if (mCell.isStart) sp.classList.add("f-mark-start");
        if (mCell.isEnd) sp.classList.add("f-mark-end");
      }
      if (!isCtrl && cand) sp.classList.add("f-cand");
      if (isCtrl && r1 === termCursorRow && c1 === termCursorCol) {
        sp.classList.add("f-cursor");
        termLastCursorEl = sp;
      }

      sp.onmousedown = (ev) => {
        if (isCtrl && !ev.shiftKey && !recMarkPickActive) {
          ev.preventDefault();
          termClickCell(r1, c1);
          return;
        }
        isDragging = true; dragStart = { r: r1, c: c1 }; dragEnd = { ...dragStart }; highlightSelection();
      };
      if (fld) {
        sp.ondragover = (ev) => {
          if (ev.dataTransfer && ev.dataTransfer.types.includes("text/x-rpa-col")) {
            ev.preventDefault();
            sp.classList.add("f-drop-ok");
          }
        };
        sp.ondragleave = () => sp.classList.remove("f-drop-ok");
        sp.ondrop = (ev) => {
          sp.classList.remove("f-drop-ok");
          const colNm = ev.dataTransfer ? ev.dataTransfer.getData("text/x-rpa-col") : "";
          if (!colNm) return;
          ev.preventDefault();
          dropExcelColOnField(fld, colNm);
        };
      }
      sp.onmouseover = () => {
        if (isDragging && (dragStart?.r === r1 || recMarkPickActive)) { dragEnd = { r: r1, c: c1 }; highlightSelection(); }
        if (hoverBar) {
          if (mCell) {
            hoverBar.textContent = `${mCell.desc} | Pos Row ${r1}, Col ${c1}`;
          } else if (!isCtrl && cand) {
            const dLbl = cand.dir === "right" ? "Right" : (cand.dir === "left" ? "Left" : "Below");
            hoverBar.textContent = `Candidate ${dLbl} #${cand.slot} | Row ${cand.row}, Col ${cand.col} | ${cand.spec} | Val: "${cand.screen_val || "(empty)"}"`;
          } else if (fld) {
            hoverBar.textContent = `Field #${fld.idx} | Row ${fld.row}, Col ${fld.col} | ${fld.type}(${fld.len}) | Val: "${isPassFld ? "****" : ((fld.value || "").trim() || "(empty)")}"`;
          } else {
            hoverBar.textContent = `Pos Row ${r1}, Col ${c1} | Char: "${line[cIdx] === " " ? "(space)" : line[cIdx]}"`;
          }
        }
        hoverFieldIdx = fld ? fld.idx : null;
        hoveredSlotKey = (!isCtrl && cand) ? `${cand.dir}#${cand.slot}#${cand.line || 1}` : "";
        highlightHoveredFieldOnScreen();
      };
      rowCells.push(sp);
      rowDiv.appendChild(sp);
    }
    termGridCellEls.push(rowCells);
    frag.appendChild(rowDiv);
  });
  grid.appendChild(frag);
}

/* ==================== 1-CLICK AS/400 SHORTCUTS ==================== */
function quickInsertWaitScreen() {
  const target = getEffectiveTargetList();
  if (!target || !screenLines.length) { toast("Capture layar & pilih section langkah dulu.", true); return; }
  const l1 = (screenLines[0] || "").trim();
  const l2 = (screenLines[1] || "").trim();
  const pickTitle = (ln) => {
    const parts = ln.split(/\s{2,}/).map(s => s.trim()).filter(s => s.length >= 4 && !/^\d{2}[\/\-]\d{2}[\/\-]\d{2,4}$/.test(s) && !/^\d{2}:\d{2}/.test(s));
    if (parts.length) return parts.sort((a, b) => b.length - a.length)[0];
    return ln.slice(0, 32).trim();
  };
  const title = pickTitle(l1) || pickTitle(l2) || "Selection";
  pushUndoSnapshot();
  const st = { type: "wait_text", text: title, timeout: "10s" };
  target.push(st);
  if (termRecordMode) { termRecSessionSteps.push(st); termRecLastStep = null; termRecFieldKey = ""; syncRecHudBar(); }
  renderEditor(); onAfterStepChange();
  toast(`Added wait_text: "${title}", 10s`);
}

function quickInsertReadLine24() {
  const target = getEffectiveTargetList();
  if (!target || !screenLines.length) { toast("Capture layar & pilih section langkah dulu.", true); return; }
  const rowNum = screenLines.length;
  const line = screenLines[rowNum - 1] || "";
  const mCode = line.match(/([A-Z]{2,4}\d{4})/);
  let col = 3, len = 7, vname = "VMSG";
  if (mCode) {
    col = mCode.index + 1;
    len = mCode[1].length;
    vname = mCode[1].startsWith("KSM") ? "VKSM" : "VMSG";
  } else {
    const mAny = line.match(/\S+/);
    if (mAny) { col = mAny.index + 1; len = Math.min(30, Math.max(7, line.trim().length)); }
  }
  pushUndoSnapshot();
  const st = { type: "read", var: vname, row: String(rowNum), col: String(col), len: String(len) };
  target.push(st);
  if (termRecordMode) { termRecSessionSteps.push(st); termRecLastStep = null; termRecFieldKey = ""; syncRecHudBar(); }
  renderEditor(); onAfterStepChange();
  toast(`Added read: [${vname}] = ${rowNum}, ${col}, ${len}`);
}

/* ==================== VISUAL SUBFILE MAPPER WIZARD ==================== */
function openSubfileMapperModal() {
  if (!screenLines.length || !getEffectiveTargetList()) { toast("Capture layar 5250 & pilih section langkah dulu.", true); return; }
  sfCols = []; sfDragStart = null; sfDragEnd = null;
  document.getElementById("sf-row-start").value = "8";
  document.getElementById("sf-row-end").value = String(Math.min(18, Math.max(8, screenLines.length - 4)));
  document.getElementById("sf-end-text").value = "Bottom";
  document.getElementById("sf-out-sheet").value = "Subfile_Data";
  document.getElementById("sf-max-pages").value = "50";
  document.getElementById("sf-tag").value = "";
  document.getElementById("sf-col-name").value = "";
  document.getElementById("sf-sel-info").textContent = "Drag on screen above";
  document.getElementById("sf-sel-sample").textContent = "-";
  renderSubfileMapperScreen();
  renderSubfileColChips();
  renderSubfilePreviewTable();
  openModal("subfile-modal");
}

function getSubfileSelection() {
  if (!sfDragStart || !sfDragEnd || !screenLines.length) return null;
  const r = sfDragStart.r, c1 = Math.min(sfDragStart.c, sfDragEnd.c), c2 = Math.max(sfDragStart.c, sfDragEnd.c);
  return { r, c1, c2, text: (screenLines[r - 1] || "").slice(c1 - 1, c2).trim() };
}

function renderSubfileMapperScreen() {
  const grid = document.getElementById("sf-screen-grid");
  if (!grid) return;
  const r1 = parseInt(document.getElementById("sf-row-start").value || "8", 10);
  const r2 = parseInt(document.getElementById("sf-row-end").value || "18", 10);
  const sel = getSubfileSelection();
  grid.innerHTML = "";
  screenLines.forEach((line, rIdx) => {
    const rowNo = rIdx + 1;
    const inRange = rowNo >= r1 && rowNo <= r2;
    const rowDiv = document.createElement("div");
    rowDiv.style.cssText = "white-space:pre;display:flex;";
    if (inRange) rowDiv.className = "sf-row-in";
    const rn = document.createElement("span");
    rn.style.cssText = "color:#94a3b8;min-width:24px;cursor:pointer;user-select:none;";
    rn.title = "Klik untuk set Start Row (Shift+Klik untuk End Row)";
    rn.textContent = String(rowNo).padStart(2, "0") + " ";
    rn.onclick = (ev) => {
      if (ev.shiftKey) document.getElementById("sf-row-end").value = String(rowNo);
      else document.getElementById("sf-row-start").value = String(rowNo);
      renderSubfileMapperScreen(); renderSubfilePreviewTable();
    };
    rowDiv.appendChild(rn);
    for (let cIdx = 0; cIdx < line.length; cIdx++) {
      const cNo = cIdx + 1;
      const sp = document.createElement("span");
      sp.className = "sf-cell";
      sp.textContent = line[cIdx];
      if (inRange && sfCols.some(col => cNo >= col.c1 && cNo <= col.c2)) sp.classList.add("sf-col");
      if (sel && rowNo === sel.r && cNo >= sel.c1 && cNo <= sel.c2) sp.classList.add("sf-sel");
      sp.onmousedown = () => { sfDragging = true; sfDragStart = { r: rowNo, c: cNo }; sfDragEnd = { ...sfDragStart }; updateSubfileSelDisplay(); };
      sp.onmouseover = () => { if (sfDragging && sfDragStart?.r === rowNo) { sfDragEnd = { r: rowNo, c: cNo }; updateSubfileSelDisplay(); } };
      rowDiv.appendChild(sp);
    }
    grid.appendChild(rowDiv);
  });
}

function updateSubfileSelDisplay() {
  const sel = getSubfileSelection();
  document.getElementById("sf-sel-info").textContent = sel ? `Row ${sel.r}, Cols ${sel.c1}-${sel.c2}` : "Drag on screen above";
  document.getElementById("sf-sel-sample").textContent = sel ? (sel.text || "(empty)") : "-";
  renderSubfileMapperScreen();
}

function addSubfileColumnFromSel() {
  const sel = getSubfileSelection();
  if (!sel) { toast("Drag-select rentang kolom di layar subfile dulu.", true); return; }
  const nm = (document.getElementById("sf-col-name").value || "").trim().toUpperCase().replace(/[^A-Z0-9_]+/g, "_") || `COL${sfCols.length + 1}`;
  sfCols.push({ name: nm, c1: sel.c1, c2: sel.c2 });
  document.getElementById("sf-col-name").value = "";
  renderSubfileColChips();
  renderSubfileMapperScreen();
  renderSubfilePreviewTable();
}

function useSubfileSelAsEndMarker() {
  const sel = getSubfileSelection();
  if (!sel || !sel.text) { toast("Blok teks penanda akhir (mis. Bottom) dulu.", true); return; }
  document.getElementById("sf-end-text").value = sel.text;
  toast(`End Marker set to "${sel.text}".`);
}

function renderSubfileColChips() {
  const wrap = document.getElementById("sf-cols-chips");
  const btn = document.getElementById("btn-sf-insert");
  if (btn) btn.disabled = sfCols.length === 0;
  if (!wrap) return;
  if (!sfCols.length) { wrap.innerHTML = '<span class="hint" style="margin:0;">Belum ada kolom ditambahkan. Drag di layar lalu klik + Add Column.</span>'; return; }
  wrap.innerHTML = sfCols.map((c, i) => `<button type="button" class="preset-chip" onclick="sfCols.splice(${i},1);renderSubfileColChips();renderSubfileMapperScreen();renderSubfilePreviewTable()" title="Click to remove">${escAttr(c.name)}=${c.c1}-${c.c2} &#10005;</button>`).join("");
}

function renderSubfilePreviewTable() {
  const wrap = document.getElementById("sf-preview-wrap");
  if (!wrap) return;
  if (!sfCols.length) { wrap.innerHTML = '<div class="hint" style="margin:0;">Tambahkan minimal 1 kolom untuk melihat pratinjau hasil ekstraksi.</div>'; return; }
  const r1 = Math.max(1, parseInt(document.getElementById("sf-row-start").value || "8", 10));
  const r2 = Math.min(screenLines.length, parseInt(document.getElementById("sf-row-end").value || "18", 10));
  const rows = [];
  for (let r = r1; r <= r2; r++) {
    const ln = screenLines[r - 1] || "";
    const vals = sfCols.map(c => ln.slice(c.c1 - 1, c.c2).trim());
    if (vals.some(Boolean)) rows.push({ r, vals });
  }
  if (!rows.length) { wrap.innerHTML = '<div class="hint" style="margin:0;">Tidak ada teks terdeteksi pada rentang baris ini.</div>'; return; }
  wrap.innerHTML = `<table style="width:100%;border-collapse:collapse;"><thead><tr><th style="text-align:left;padding:4px 6px;border-bottom:1px solid var(--border);color:var(--muted);">Row</th>${sfCols.map(c => `<th style="text-align:left;padding:4px 6px;border-bottom:1px solid var(--border);color:#7dd3fc;">${escAttr(c.name)}</th>`).join("")}</tr></thead><tbody>` +
    rows.map(rw => `<tr><td style="padding:3px 6px;border-bottom:1px solid var(--border-soft);color:var(--muted);">${rw.r}</td>${rw.vals.map(v => `<td style="padding:3px 6px;border-bottom:1px solid var(--border-soft);">${escAttr(v)}</td>`).join("")}</tr>`).join("") + `</tbody></table>`;
}

function commitSubfileMapperStep() {
  const target = getEffectiveTargetList();
  if (!target || !sfCols.length) return;
  const r1 = Math.max(1, parseInt(document.getElementById("sf-row-start").value || "8", 10));
  const r2 = Math.max(r1, parseInt(document.getElementById("sf-row-end").value || "18", 10));
  const colsStr = sfCols.map(c => `${c.name}=${c.c1}-${c.c2}`).join(" | ");
  pushUndoSnapshot();
  const st = {
    type: "read_subfile",
    rows: `${r1}-${r2}`,
    cols: colsStr,
    end_text: (document.getElementById("sf-end-text").value || "Bottom").trim(),
    max_pages: String(document.getElementById("sf-max-pages").value || "50"),
    out_sheet: (document.getElementById("sf-out-sheet").value || "Subfile_Data").trim(),
    tag: (document.getElementById("sf-tag").value || "").trim(),
    out_file: ""
  };
  target.push(st);
  if (termRecordMode) {
    termRecSessionSteps.push(st);
    termRecLastStep = st;
    termRecFieldKey = "";
    syncRecHudBar();
  }
  closeModal("subfile-modal");
  renderSubList();
  renderEditor();
  scrollRecordedStepIntoView(st, true);
  onAfterStepChange(!termRecordMode, { skipGrid: termRecordMode, debounceMs: 400 });
  toast(`Added read_subfile: rows ${r1}-${r2} (${sfCols.length} columns).`);
  if (termRecordMode) document.getElementById("screen-grid")?.focus();
}

/* ==================== SMART VARIABLE AUTOCOMPLETE ([) & AUTO-LOAD EXCEL ==================== */
async function autoLoadDesignerExcelCols(path, preferSheet = "") {
  const p = String(path || "").trim();
  if (!p || !/\.(xlsx|xls|xlsm|xlsb)$/i.test(p)) return;
  const info = await api("/api/excel/info", { path: p });
  if (info.status === "OK") {
    excelMetaCache = info;
    const sh = (preferSheet && info.sheets.includes(preferSheet)) ? preferSheet : info.default_sheet;
    excelColsCache = info.columns_by_sheet?.[sh] || [];
    renderChips();
  }
}

function getCategorizedVarSuggestions() {
  const out = [], seen = new Set();
  const add = (name, cat) => {
    const k = String(name || "").trim();
    if (!k || seen.has(k)) return;
    seen.add(k);
    out.push({ name: k, cat });
  };
  (excelColsCache || []).forEach(c => add(c, "excel"));
  const scan = (arr) => {
    for (const s of (arr || [])) {
      if (["read", "read_near", "var", "ask"].includes(s.type) && s.var) add(s.var, "var");
      if (s.type === "lookup") (s.gets || []).forEach(g => { if (g.var || g.col) add(g.var || g.col, "var"); });
      if (s.thenSteps) scan(s.thenSteps);
      if (s.elseSteps) scan(s.elseSteps);
      if (s.steps) scan(s.steps);
    }
  };
  scan(cfgObj?.setup); scan(cfgObj?.loop); scan(cfgObj?.end); scan(cfgObj?.on_error);
  Object.values(cfgObj?.subs || {}).forEach(scan);
  (cfgObj?.tables || []).forEach(t => { if (t.name) add(t.name, "table"); });
  BUILTIN_VARS.forEach(b => add(b, "builtin"));
  return out;
}

function hideVarAutocomplete() {
  const m = document.getElementById("var-ac-menu");
  if (m) m.style.display = "none";
  varAcActiveInput = null; varAcItems = []; varAcStartPos = -1;
}

function showVarAutocomplete(inp) {
  const pos = inp.selectionStart ?? 0;
  const before = inp.value.slice(0, pos);
  const m = before.match(/\[([A-Za-z0-9_]*)$/);
  if (!m) { hideVarAutocomplete(); return; }
  const q = m[1].toLowerCase();
  const all = getCategorizedVarSuggestions();
  const filtered = all.filter(it => !q || it.name.toLowerCase().includes(q)).slice(0, 18);
  if (!filtered.length) { hideVarAutocomplete(); return; }

  varAcActiveInput = inp;
  varAcItems = filtered;
  varAcSelIdx = 0;
  varAcStartPos = pos - m[0].length;

  const menu = document.getElementById("var-ac-menu");
  const rect = inp.getBoundingClientRect();
  menu.style.left = Math.min(window.innerWidth - 270, Math.max(8, rect.left)) + "px";
  menu.style.top = (rect.bottom + 220 > window.innerHeight ? Math.max(8, rect.top - 220) : (rect.bottom + 3)) + "px";
  renderVarAutocompleteItems();
  menu.style.display = "block";
}

function renderVarAutocompleteItems() {
  const menu = document.getElementById("var-ac-menu");
  if (!menu) return;
  const tagLbl = { excel: "EXCEL", var: "VAR", table: "TABLE", builtin: "SYS" };
  menu.innerHTML = varAcItems.map((it, i) => `<div class="var-ac-item ${i === varAcSelIdx ? "active" : ""}" data-aci="${i}">
    <span>[${escAttr(it.name)}]</span>
    <span class="var-ac-tag t-${it.cat}">${tagLbl[it.cat] || "VAR"}</span>
  </div>`).join("");
  menu.querySelectorAll(".var-ac-item").forEach(el => {
    el.addEventListener("mousedown", (ev) => {
      ev.preventDefault();
      applyVarAutocomplete(Number(el.dataset.aci));
    });
  });
}

function applyVarAutocomplete(idx) {
  const it = varAcItems[idx];
  const inp = varAcActiveInput;
  if (!it || !inp || varAcStartPos < 0) { hideVarAutocomplete(); return; }
  const endPos = inp.selectionEnd ?? inp.value.length;
  const token = `[${it.name}]`;
  inp.value = inp.value.slice(0, varAcStartPos) + token + inp.value.slice(endPos);
  const newCaret = varAcStartPos + token.length;
  inp.setSelectionRange(newCaret, newCaret);
  inp.dispatchEvent(new Event("input", { bubbles: true }));
  hideVarAutocomplete();
  inp.focus();
}

function initVarAutocompleteListeners() {
  const area = document.getElementById("editor-area");
  if (!area || area.dataset.acWired) return;
  area.dataset.acWired = "1";
  area.addEventListener("input", (e) => {
    const t = e.target;
    if (t && (t.tagName === "TEXTAREA" || (t.tagName === "INPUT" && t.type === "text"))) {
      showVarAutocomplete(t);
    }
  });
  area.addEventListener("keydown", (e) => {
    const menu = document.getElementById("var-ac-menu");
    if (!menu || menu.style.display !== "block" || !varAcItems.length) return;
    if (e.key === "ArrowDown") { e.preventDefault(); varAcSelIdx = (varAcSelIdx + 1) % varAcItems.length; renderVarAutocompleteItems(); }
    else if (e.key === "ArrowUp") { e.preventDefault(); varAcSelIdx = (varAcSelIdx - 1 + varAcItems.length) % varAcItems.length; renderVarAutocompleteItems(); }
    else if (e.key === "Enter" || e.key === "Tab") { e.preventDefault(); applyVarAutocomplete(varAcSelIdx); }
    else if (e.key === "Escape") { e.preventDefault(); hideVarAutocomplete(); }
  });
  area.addEventListener("focusout", () => setTimeout(hideVarAutocomplete, 140));
}
function getSelectionInfo() {
  if (!dragStart || !dragEnd || !screenLines.length) return null;
  const r = dragStart.r, c1 = Math.min(dragStart.c, dragEnd.c), c2 = Math.max(dragStart.c, dragEnd.c);
  return { r, c: c1, c2, len: c2 - c1 + 1, text: (screenLines[r - 1] || "").slice(c1 - 1, c2).trim() };
}
function hasLabelBoundaryJS(r1b, cStart1b, cEnd1b) {
  if (r1b < 1 || r1b > screenLines.length || cEnd1b < cStart1b) return false;
  const line = screenLines[r1b - 1] || "";
  const buf = line.slice(Math.max(0, cStart1b - 1), Math.max(0, cEnd1b)).split("");
  for (const f of (screenFields || [])) {
    if (f.protected || Number(f.row) !== r1b) continue;
    const fc1 = Number(f.col), fc2 = fc1 + Math.max(1, Number(f.len || 1)) - 1;
    const ov1 = Math.max(cStart1b, fc1), ov2 = Math.min(cEnd1b, fc2);
    for (let c = ov1; c <= ov2; c++) {
      const idx = c - cStart1b;
      if (idx >= 0 && idx < buf.length) buf[idx] = " ";
    }
  }
  return /[A-Za-z0-9]{3,}|[A-Za-z]{2,}\s*(?:[:=]|\.\s*\.)/.test(buf.join(""));
}
function computeLocalCandidatesForSelection(info, dirFilter = "") {
  if (!info || !screenFields.length) return [];
  const dFlt = ["right", "left", "below"].includes(String(dirFilter || "").toLowerCase()) ? String(dirFilter).toLowerCase() : "";
  const rLbl = info.r, c1 = info.c, c2 = info.c2;
  const sameRow = screenFields.filter(f => !f.protected && Number(f.row) === rLbl);
  const cands = [];
  const mkSpec = (f) => `${(f.hidden ? "PASS" : (f.type || "ALPHA")).toUpperCase()}(${Math.max(1, Number(f.len || 1))})`;
  const mkFe = (f) => ["NUM", "NUMERIC", "SIGNED"].includes((f.type || "").toUpperCase()) ? "yes" : "no";

  // 1. Right (strictly same row rLbl)
  const rightFound = [];
  if (!dFlt || dFlt === "right") {
    const rightPool = sameRow.filter(f => Number(f.col) > c2).sort((a, b) => Number(a.col) - Number(b.col));
    let prevEnd = c2;
    for (const rf of rightPool) {
      const rc = Number(rf.col);
      if (hasLabelBoundaryJS(rLbl, prevEnd + 1, rc - 1)) break;
      const cd = {
        dir: "right", slot: rightFound.length + 1, line: 1, row: Number(rf.row), col: rc, len: Math.max(1, Number(rf.len || 1)),
        spec: mkSpec(rf), field_exit: mkFe(rf), screen_val: String(rf.value || "").trim(), idx: Number(rf.idx || 0)
      };
      rightFound.push(cd); cands.push(cd);
      prevEnd = rc + cd.len - 1;
    }
  }

  // 2. Left (strictly same row rLbl — runs even if right fields exist when dFlt === "left")
  if (dFlt === "left" || (!dFlt && !rightFound.length)) {
    const leftPool = sameRow.filter(f => (Number(f.col) + Math.max(1, Number(f.len || 1)) - 1) < c1).sort((a, b) => Number(b.col) - Number(a.col));
    const leftPicked = [];
    let rightEdge = c1;
    for (const lf of leftPool) {
      const lc1 = Number(lf.col), lc2 = lc1 + Math.max(1, Number(lf.len || 1)) - 1;
      if (hasLabelBoundaryJS(rLbl, lc2 + 1, rightEdge - 1)) break;
      leftPicked.push(lf);
      rightEdge = lc1;
    }
    // Consistent with backend runtime: slot #1 is the nearest field to the left of the label
    leftPicked.forEach((lf, i) => cands.push({
      dir: "left", slot: i + 1, line: 1, row: Number(lf.row), col: Number(lf.col), len: Math.max(1, Number(lf.len || 1)),
      spec: mkSpec(lf), field_exit: mkFe(lf), screen_val: String(lf.value || "").trim(), idx: Number(lf.idx || 0)
    }));
  }

  // 3. Below (strictly row rLbl + 1 — right & left NEVER leak across rows!)
  if ((dFlt === "below" || (!dFlt && !cands.length)) && rLbl < screenLines.length) {
    const bRow = rLbl + 1;
    const bPool = screenFields.filter(f => !f.protected && Number(f.row) === bRow && !((Number(f.col) + Math.max(1, Number(f.len || 1)) - 1) < (c1 - 4) || Number(f.col) > (c2 + 8)))
      .sort((a, b) => Number(a.col) - Number(b.col));
    bPool.forEach((bf, i) => cands.push({
      dir: "below", slot: i + 1, line: 1, row: Number(bf.row), col: Number(bf.col), len: Math.max(1, Number(bf.len || 1)),
      spec: mkSpec(bf), field_exit: mkFe(bf), screen_val: String(bf.value || "").trim(), idx: Number(bf.idx || 0)
    }));
  }
  return cands;
}
let pickerDirMode = "";

function setPickerDirMode(dir) {
  pickerDirMode = ["right", "left", "below"].includes(String(dir || "").toLowerCase()) ? String(dir).toLowerCase() : "";
  document.querySelectorAll("#picker-dir-switch .seg-btn").forEach(btn => {
    btn.classList.toggle("active", (btn.dataset.pdir || "") === pickerDirMode);
  });
  highlightSelection();
}

function switchPickerActionTab(tabName) {
  document.querySelectorAll(".picker-act-tab").forEach(b => b.classList.toggle("active", b.dataset.pact === tabName));
  const showAll = (tabName === "all");
  document.querySelectorAll(".picker-act-pane").forEach(p => p.classList.toggle("active", showAll || p.id === ("pact-" + tabName)));
}

function guessSubfileRowRange(selectedRow) {
  const maxR = Math.max(24, screenLines.length || 24);
  const fRows = (screenFields || [])
    .map(f => Number(f.row || 0))
    .filter(r => r >= 4 && r <= maxR - 3);
  if (fRows.length >= 2) {
    const minR = Math.min(...fRows);
    const maxFR = Math.max(...fRows);
    if (selectedRow >= minR && selectedRow <= maxFR) {
      return `${minR}-${maxFR}`;
    }
  }
  return "";
}

function renderPickerFloatBar(info) {
  const bar = document.getElementById("picker-float-bar");
  if (!bar) return;
  if (!info || pickerInteractMode === "control") {
    bar.classList.remove("open");
    bar.innerHTML = "";
    return;
  }
  const hitFld = findFieldAt(info.r, info.c);
  const isFieldSel = !!hitFld && screenCandidates.length === 0;
  const tag = isFieldSel ? `Field R${hitFld.row},C${hitFld.col}` : `Row ${info.r} (${screenCandidates.length} cand)`;
  const btns = isFieldSel
    ? [
        { k: "fill_at", lbl: "+ FILL_AT", cls: "btn-primary" },
        { k: "read", lbl: "+ READ", cls: "btn-blue" },
        { k: "type_at", lbl: "+ TYPE_AT", cls: "" },
        { k: "mark_coord", lbl: "+ MARK COORD", cls: "btn-danger" },
      ]
    : [
        { k: "fill", lbl: "+ SMART FILL", cls: "btn-primary" },
        { k: "fill_row", lbl: "+ FILL_ROW", cls: "btn-amber" },
        { k: "read_near", lbl: "+ READ_NEAR", cls: "btn-blue" },
        { k: "mark_field", lbl: "+ MARK FIELD", cls: "btn-danger" },
        { k: "if_exists", lbl: "+ IF exists()", cls: "btn-purple" },
      ];
  bar.innerHTML = `<span class="picker-float-tag">${escAttr(tag)}</span>` +
    btns.map(b => `<button class="btn btn-sm ${b.cls}" onclick="applyPicked('${b.k}')">${b.lbl}</button>`).join("") +
    `<button class="btn btn-sm" style="margin-left:auto;padding:2px 6px;" onclick="dragStart=null;dragEnd=null;highlightSelection()" title="Clear selection">&#10005;</button>`;
  bar.classList.add("open");
}

function highlightSelection() {
  document.querySelectorAll(".s-cell").forEach(el => { el.classList.remove("f-sel"); el.classList.remove("f-cand"); });
  if (recMarkPickActive && dragStart && dragEnd) {
    const r1 = Math.min(dragStart.r, dragEnd.r), r2 = Math.max(dragStart.r, dragEnd.r);
    const c1 = Math.min(dragStart.c, dragEnd.c), c2 = Math.max(dragStart.c, dragEnd.c);
    for (let r = r1; r <= r2; r++) {
      document.querySelectorAll(`.s-cell[data-r="${r}"]`).forEach(el => {
        const c = Number(el.dataset.c);
        if (c >= c1 && c <= c2) el.classList.add("f-sel");
      });
    }
    return;
  }
  const info = getSelectionInfo();
  const cb = document.getElementById("pick-cand-badge");
  if (!info) {
    screenCandidates = [];
    if (cb) cb.textContent = "";
    renderPickerFloatBar(null);
    syncAllButtonStates();
    return;
  }
  document.querySelectorAll(`.s-cell[data-r="${info.r}"]`).forEach(el => {
    const c = Number(el.dataset.c);
    if (c >= info.c && c <= info.c2) el.classList.add("f-sel");
  });
  document.getElementById("pick-coord").textContent = `Row ${info.r}, Col ${info.c}-${info.c2} (Len ${info.len})`;
  document.getElementById("pick-text").textContent = info.text || "(spasi)";
  screenCandidates = computeLocalCandidatesForSelection(info, pickerDirMode);
  for (const cd of screenCandidates) {
    const cEnd = cd.col + Math.max(1, cd.len) - 1;
    document.querySelectorAll(`.s-cell[data-r="${cd.row}"]`).forEach(el => {
      const c = Number(el.dataset.c);
      if (c >= cd.col && c <= cEnd) el.classList.add("f-cand");
    });
  }
  const dirLbl = pickerDirMode ? ` [${pickerDirMode}]` : "";
  if (cb) cb.textContent = screenCandidates.length ? `(${screenCandidates.length} candidate fields${dirLbl})` : (pickerDirMode ? `(0 fields ${dirLbl})` : "");
  renderPickerFloatBar(info);
  syncAllButtonStates();
}
async function applyPicked(kind) {
  const info = getSelectionInfo();
  if (!info) { toast("Blok dulu teks label atau field di layar hijau.", true); return; }
  const target = getEffectiveTargetList(); if (!target) { toast("Pindah dulu ke [SETUP], [LOOP], [END], atau [SUB].", true); return; }

  const sess = document.getElementById("pick-session").value;
  let cands = screenCandidates;
  if (kind === "fill" || kind === "read_near" || kind === "mark_field") {
    const res = await api("/api/pcomm/screen", {
      session: sess, emulator: getActiveEmulatorPref(),
      label: info.text, row: info.r, col_start: info.c, col_end: info.c2,
      dir_filter: pickerDirMode || ""
    });
    if (res.status === "OK") {
      screenLines = res.lines || screenLines;
      screenFields = res.fields || screenFields;
      cands = res.candidates || [];
      screenCandidates = cands;
      renderScreenGrid();
      renderRawFieldListPanel();
      highlightSelection();
      const cb = document.getElementById("pick-cand-badge");
      if (cb) cb.textContent = cands.length ? `(${cands.length} candidate fields)` : "";
    }
  }

  pushUndoSnapshot();
  let added = null;
  const fallbackDir = pickerDirMode || "right";
  if (kind === "read") {
    added = { type: "read", var: "VDATA", row: String(info.r), col: String(info.c), len: String(info.len) };
  } else if (kind === "fill_at") {
    const hitFld = findFieldAt(info.r, info.c);
    const useRow = hitFld ? String(hitFld.row) : String(info.r);
    const useCol = hitFld ? String(hitFld.col) : String(info.c);
    const fType = hitFld ? (hitFld.hidden ? "PASS" : (hitFld.type || "ALPHA").toUpperCase()) : "";
    const useSpec = hitFld ? `${fType}(${Math.max(1, Number(hitFld.len || info.len || 1))})` : "";
    const useFe = (fType === "NUM" || fType === "SIGNED") ? "yes" : "no";
    added = { type: "fill_at", row: useRow, col: useCol, value: "", spec: useSpec, field_exit: useFe, mark: "off", mark_style: "fill", save_before: "", save_after: "" };
  } else if (kind === "type_at") {
    const hitFld = findFieldAt(info.r, info.c);
    added = { type: "type_at", row: hitFld ? String(hitFld.row) : String(info.r), col: hitFld ? String(hitFld.col) : String(info.c), value: "" };
  } else if (kind === "fill") {
    const cleanLbl = info.text.replace(/[\s.:=\-]+$/, "").trim() || info.text;
    const strictCands = (cands || []).filter(cd => {
      const d = String(cd.dir || "right").toLowerCase();
      if (d === "right" || d === "left") return Number(cd.row) === info.r;
      if (d === "below") return Number(cd.row) === info.r + 1;
      return true;
    });
    if (strictCands.length >= 2) {
      const slots = strictCands.map(cd => ({
        slot: String(cd.slot), dir: cd.dir, line: "1",
        spec: cd.spec || "", screen_val: cd.screen_val || "", value: "",
        field_exit: cd.field_exit || "no", disabled: false
      }));
      added = { type: "fill", label: cleanLbl, value: "", slots };
    } else if (strictCands.length === 1) {
      const cd = strictCands[0];
      added = { type: "fill", label: cleanLbl, value: "", dir: cd.dir, slot: String(cd.slot), line: "1", spec: cd.spec || "", field_exit: cd.field_exit || "no", mark: "off", mark_style: "fill", save_before: "", save_after: "", slots: [] };
    } else {
      added = { type: "fill", label: cleanLbl, value: "", dir: fallbackDir, slot: "1", line: "1", spec: "", field_exit: "no", mark: "off", mark_style: "fill", save_before: "", save_after: "", slots: [] };
    }
  } else if (kind === "fill_row") {
    const frDir = (pickerDirMode === "right") ? "right" : "left";
    const cleanSpan = String(info.text || "").replace(/\s+/g, " ").trim();
    const autoRows = guessSubfileRowRange(info.r);
    added = {
      type: "fill_row", match: cleanSpan, value: "", col: "", dir: frDir, slot: "1",
      rows: autoRows, spec: "", field_exit: "no", erase: "yes",
      scroll: "off", max_pages: "50", end: "Bottom", exact: "no",
      mark: "off", mark_target: "field", mark_style: "fill", save_before: "", save_after: ""
    };
  } else if (kind === "read_near") {
    const firstC = cands[0] || {};
    added = { type: "read_near", var: "VNEAR", label: info.text, dir: firstC.dir || fallbackDir, slot: String(firstC.slot || 1), len: String(firstC.len || 20) };
  } else if (kind === "focus") {
    const firstC = cands[0] || {};
    added = { type: "focus", label: info.text, dir: firstC.dir || fallbackDir, slot: String(firstC.slot || 1) };
  } else if (kind === "cursor_at") {
    added = { type: "cursor_at", row: String(info.r), col: String(info.c) };
  } else if (kind === "cursor_text") {
    added = { type: "cursor_text", text: info.text, rows: "", occurrence: "1", offset_col: "0", case: "no" };
  } else if (kind === "wait_text") {
    added = { type: "wait_text", text: info.text, timeout: "10s" };
  } else if (kind === "if_exists") {
    const condStr = `exists(${JSON.stringify(info.text)})`;
    const items = [{ kind: "cond", not: false, left: "__SCREEN__", op: "exists", right: info.text }];
    added = { type: "if", cond: condStr, condMode: "builder", condTree: { logic: "AND", not: false, items }, thenSteps: [], elseSteps: [] };
  } else if (kind === "mark_field") {
    const cleanLbl = info.text.replace(/[\s.:=\-]+$/, "").trim() || info.text;
    const firstC = cands[0] || {};
    const useDir = firstC.dir || fallbackDir;
    const sameRowCands = cands.filter(c => c.dir === useDir && Number(c.row) === (useDir === "below" ? info.r + 1 : info.r));
    added = { type: "mark", mode: "field", target: cleanLbl, dir: useDir, slot: sameRowCands.length >= 2 ? "all" : String(firstC.slot || 1), line: "1", style: "fill", label: "", color: "", width: "" };
  } else if (kind === "mark_text") {
    added = { type: "mark", mode: "text", text: info.text, rows: "", occurrence: "1", case: "no", style: "fill", label: "", color: "", width: "" };
  } else if (kind === "mark_coord") {
    added = { type: "mark", mode: "coord", row: String(info.r), end_row: "", col: String(info.c), len: String(info.len), style: "fill", label: "", color: "", width: "" };
  }

  if (added) {
    target.push(added);
    const guarded = maybeAppendAutoGuard(target, added);
    renderEditor(); onAfterStepChange();
    const slotMsg = (added.type === "fill" && added.slots?.length >= 2)
      ? ` (${added.slots.length} slot)`
      : ((added.type === "fill_at" || added.type === "type_at" || added.type === "cursor_at")
          ? ` (R${added.row}, C${added.col}${added.spec ? ", " + added.spec : ""})`
          : (added.type === "fill_row" && added.rows ? ` (rows=${added.rows})` : (added.type === "cursor_text" ? ` ("${added.text}")` : "")));
    toast(`Ditambahkan '${added.type}:'${slotMsg}${guarded ? " + Auto-Guard IF" : ""} ke ${activePickerTarget ? activePickerTarget.label : "Root Block"}.`);
  }
}

/* ==================== v18.2 / v20.6 LIVE EXCEL 5-ROW DATA STRIP ==================== */
let excelStripUserCollapsed = false;

function setLiveExcelStripCollapsed(collapsed) {
  const box = document.getElementById("live-excel-strip");
  const btn = document.getElementById("btn-excel-strip-toggle");
  if (!box) return;
  box.classList.toggle("collapsed", !!collapsed);
  if (btn) btn.innerHTML = collapsed ? "&#9656;" : "&#9662;";
}

function toggleLiveExcelStrip() {
  const box = document.getElementById("live-excel-strip");
  if (!box) return;
  const nextCol = !box.classList.contains("collapsed");
  excelStripUserCollapsed = nextCol;
  setLiveExcelStripCollapsed(nextCol);
  if (!nextCol) loadLiveExcelStrip(false, false);
}

async function loadLiveExcelStrip(showToast = false, autoExpand = false) {
  const metaEl = document.getElementById("excel-strip-meta");
  const chipsEl = document.getElementById("excel-strip-chips");
  const tblEl = document.getElementById("excel-strip-tbl");
  if (!metaEl || !chipsEl || !tblEl) return;
  syncDynamicVisibility();
  const src = String(cfgObj?.headers?.source_path || "").trim();
  const sh = String(cfgObj?.headers?.source_sheet || "").trim();
  const mode = String(cfgObj?.headers?.mode || "none").toLowerCase();
  if (!src || mode === "none") {
    metaEl.textContent = "No data source";
    chipsEl.innerHTML = "";
    tblEl.innerHTML = "";
    setLiveExcelStripCollapsed(true);
    return;
  }
  const r = await api("/api/excel/preview", { path: src, sheet: sh, max_rows: 5 });
  if (r.status !== "OK") {
    metaEl.textContent = "Preview error";
    chipsEl.innerHTML = `<span style="font-size:11px;color:var(--red);">${escAttr(r.msg || "Gagal memuat preview")}</span>`;
    tblEl.innerHTML = "";
    if (autoExpand) { excelStripUserCollapsed = false; setLiveExcelStripCollapsed(false); }
    if (showToast) toast(r.msg || "Gagal memuat preview Excel.", true);
    return;
  }
  const cols = r.columns || [];
  const rows = r.rows || [];
  metaEl.textContent = `${r.sheet ? r.sheet + " · " : ""}${r.total_rows || 0} rows · ${cols.length} cols`;
  chipsEl.innerHTML = cols.length
    ? cols.map(c => `<span class="excel-col-chip" draggable="true" ondragstart="onExcelStripColDrag(event,'${escAttr(c)}')" onclick="onExcelStripColClick('${escAttr(c)}')" title="Tarik &amp; lepas [${escAttr(c)}] ke kotak input di layar 5250 kanan untuk buat step Fill otomatis! (Atau klik untuk sisipkan/salin)">[${escAttr(c)}]</span>`).join("")
    : '<span style="font-size:11px;color:var(--muted);">No header columns found.</span>';
  if (cols.length && rows.length) {
    const ths = '<th>#</th>' + cols.map(c => `<th>${escAttr(c)}</th>`).join("");
    const trs = rows.map((row, ri) => `<tr><td style="color:var(--muted)">${ri + 1}</td>${cols.map((_, ci) => `<td>${escAttr(row[ci] || "")}</td>`).join("")}</tr>`).join("");
    tblEl.innerHTML = `<table><thead><tr>${ths}</tr></thead><tbody>${trs}</tbody></table>`;
  } else {
    tblEl.innerHTML = '<div style="padding:8px 12px;font-size:11px;color:var(--muted);">No data rows found.</div>';
  }
  if (dataPreviewOpen && (autoExpand || !excelStripUserCollapsed)) {
    if (autoExpand) excelStripUserCollapsed = false;
    setLiveExcelStripCollapsed(false);
  }
  if (showToast) toast(`Live Data Preview dimuat (${r.total_rows || 0} baris, ${cols.length} kolom).`);
}

function onExcelStripColDrag(ev, colName) {
  ev.dataTransfer.effectAllowed = "copy";
  ev.dataTransfer.setData("text/x-rpa-col", colName);
  ev.dataTransfer.setData("text/plain", "[" + colName + "]");
}

function onExcelStripColClick(colName) {
  const tok = "[" + colName + "]";
  if (lastFocusedInput && document.body.contains(lastFocusedInput)) {
    const s = lastFocusedInput.selectionStart ?? lastFocusedInput.value.length;
    const e = lastFocusedInput.selectionEnd ?? lastFocusedInput.value.length;
    lastFocusedInput.value = lastFocusedInput.value.slice(0, s) + tok + lastFocusedInput.value.slice(e);
    lastFocusedInput.dispatchEvent(new Event("input", { bubbles: true }));
    lastFocusedInput.focus();
    toast(`Disisipkan ${tok} ke input aktif.`);
  } else {
    if (navigator.clipboard) navigator.clipboard.writeText(tok).catch(() => {});
    toast(`Disalin ${tok} — atau tarik chip langsung ke kotak field di layar 5250!`);
  }
}

function dropExcelColOnField(fld, colName) {
  const target = getEffectiveTargetList();
  if (!target) { toast("Pilih dulu blok [SETUP], [LOOP], [END], atau [SUB] sebelum drop kolom.", true); return; }
  const tok = "[" + colName + "]";
  const rowLine = String(screenLines[(Number(fld.row) || 1) - 1] || "");
  const leftPart = rowLine.slice(0, Math.max(0, (Number(fld.col) || 1) - 1)).replace(/[\.\:\s]+$/, "").trim();
  const segs = leftPart ? leftPart.split(/\s{2,}/) : [];
  const guessLbl = segs.length ? segs[segs.length - 1].replace(/[:.]+$/, "").trim() : "";
  const fType = fld.hidden ? "PASS" : String(fld.type || "ALPHA").toUpperCase();
  const useSpec = `${fType}(${Math.max(1, Number(fld.len || 1))})`;
  const useFe = (fType === "NUM" || fType === "SIGNED") ? "yes" : "no";
  pushUndoSnapshot();
  if (guessLbl && guessLbl.length >= 2 && guessLbl.length <= 34) {
    target.push({ type: "fill", label: guessLbl, value: tok, dir: "right", slot: "1", line: "1", spec: useSpec, field_exit: useFe, slots: [] });
    toast(`Auto-Fill dibuat: "${guessLbl}" = ${tok}`);
  } else {
    target.push({ type: "fill_at", row: String(fld.row), col: String(fld.col), value: tok, spec: useSpec, field_exit: useFe });
    toast(`Auto-Fill Coord dibuat: (${fld.row}, ${fld.col}) = ${tok}`);
  }
  renderEditor();
  onAfterStepChange();
}

async function testRow1FromStrip() {
  if (!cfgObj) return;
  const ser = await api("/api/configs/serialize", { cfg: cfgObj });
  if (ser.status !== "OK") { toast(ser.msg || "Gagal serialisasi config.", true); return; }
  const sess = (document.getElementById("pick-session")?.value) || cfgObj?.headers?.session || "A";
  const r = await api("/api/runner/start", {
    name: `TEST_ROW1_${cfgObj.name || "CONFIG"}`,
    config_text: ser.text,
    overrides: { start_row: "1", end_row: "1", session: sess }
  });
  if (r.status !== "OK") { toast(r.msg || "Pre-flight Test Row #1 gagal.", true); return; }
  toast(`Test Row #1 dimulai pada Session ${sess}!`);
  switchTab("monitor", document.getElementById("tab-btn-monitor"));
}

async function scanAllScreenFields() {
  if (!screenLines.length) {
    const ok = await grabLiveScreen({ silent: true, scan_all: true });
    if (!ok) return;
  } else {
    const sess = document.getElementById("pick-session").value;
    const res = await api("/api/pcomm/screen", { session: sess, scan_all: true, emulator: getActiveEmulatorPref() });
    if (res.status !== "OK") { toast(res.msg, true); return; }
    screenLines = res.lines || screenLines;
    screenFields = res.fields || screenFields;
    scannedGroups = res.form_groups || [];
    renderScreenGrid();
    renderRawFieldListPanel();
  }
  const panel = document.getElementById("scan-form-panel");
  const listEl = document.getElementById("scan-form-list");
  document.getElementById("scan-group-count").textContent = String(scannedGroups.length);
  if (!scannedGroups.length) {
    listEl.innerHTML = '<div class="hint">Tidak ditemukan pasangan label &amp; kotak input di layar ini. Lihat daftar "Semua Kotak Input Layar" di bawah.</div>';
    panel.style.display = "block";
    return;
  }
  listEl.innerHTML = scannedGroups.map((g, gi) => {
    const specSummary = (g.candidates || []).map(c => `${c.dir[0].toUpperCase()}#${c.slot}:${c.spec}`).join(", ");
    return `<div class="field-list-row">
      <label class="chk" style="margin:0;flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;">
        <input type="checkbox" class="scan-grp-chk" data-gi="${gi}" checked>
        <b style="color:#fff;">${escAttr(g.label)}</b> <span style="font-size:10.5px;color:#7dd3fc;">(${escAttr(specSummary)})</span>
      </label>
    </div>`;
  }).join("");
  panel.style.display = "block";
  toast(`Scan selesai: ${scannedGroups.length} kelompok label+field terdeteksi.`);
}

function insertScannedGroups() {
  const target = getEffectiveTargetList();
  if (!target) { toast("Pilih dulu [SETUP], [LOOP], [END], [ON_ERROR], atau [SUB].", true); return; }
  const checkedIndices = Array.from(document.querySelectorAll(".scan-grp-chk:checked")).map(el => Number(el.dataset.gi));
  if (!checkedIndices.length) { toast("Centang minimal satu hasil scan.", true); return; }
  pushUndoSnapshot();
  let guardCount = 0;
  for (const gi of checkedIndices) {
    const g = scannedGroups[gi];
    if (!g) continue;
    const gRow = Number(g.row || 0);
    const cands = (g.candidates || []).filter(cd => {
      const d = String(cd.dir || "right").toLowerCase();
      if (gRow > 0 && (d === "right" || d === "left")) return Number(cd.row) === gRow;
      if (gRow > 0 && d === "below") return Number(cd.row) === gRow + 1;
      return true;
    });
    let added = null;
    if (cands.length >= 2) {
      added = {
        type: "fill", label: g.label, value: "",
        slots: cands.map(cd => ({
          slot: String(cd.slot), dir: cd.dir, line: "1",
          spec: cd.spec || "", screen_val: cd.screen_val || "", value: "",
          field_exit: cd.field_exit || "no", disabled: false
        }))
      };
    } else {
      const cd = cands[0] || {};
      added = {
        type: "fill", label: g.label, value: "",
        dir: cd.dir || "right", slot: String(cd.slot || 1), line: "1",
        spec: cd.spec || "", field_exit: cd.field_exit || "no", slots: []
      };
    }
    target.push(added);
    if (maybeAppendAutoGuard(target, added)) guardCount++;
  }
  document.getElementById("scan-form-panel").style.display = "none";
  renderEditor(); onAfterStepChange();
  toast(`${checkedIndices.length} field form ditambahkan${guardCount ? ` (+ ${guardCount} Auto-Guard IF)` : ""}.`);
}
function insertPickedToInput(asExists) {
  const info = getSelectionInfo(); if (!info || !info.text) { toast("Blok dulu teks di layar hijau.", true); return; }
  insertChip(asExists ? `exists(${JSON.stringify(info.text)})` : info.text);
}

/* ==================== TAB 1 RUNNER ==================== */
let lastSessionScanHint = "";
async function detectPcommSessions(silent = false) {
  if (isRunnerActive) {
    if (!silent) toast("Engine RPA sedang berjalan. Tunggu selesai sebelum Deteksi Sesi agar COM/EHLLAPI tidak bentrok.", true);
    return;
  }
  const sel = document.getElementById("run-session"), pickSel = document.getElementById("pick-session"), cur = sel.value || "A";
  const r = await api("/api/pcomm/sessions");
  if (r.status !== "OK") {
    detectedSessions = [];
    lastSessionScanHint = "";
    document.getElementById("session-title-hint").innerHTML = `<span style="color:#f87171;">Error Deteksi 5250: ${escAttr(r.msg || "Gagal akses PCOMM/ACS")}</span>`;
    if (!silent) toast("Error Emulator: " + (r.msg || "Gagal deteksi"), true);
    return;
  }
  detectedSessions = Array.isArray(r.sessions) ? r.sessions : (r.sessions ? [r.sessions] : []);
  lastSessionScanHint = String(r.hint || "").trim();
  const mapByName = {}; detectedSessions.forEach(s => mapByName[s.name.toUpperCase()] = s);
  const names = Array.from(new Set([...detectedSessions.map(s => s.name.toUpperCase()), "A", "B", "C", "D", "E", "F"]));
  sel.innerHTML = `<option value="AUTO" ${cur === "AUTO" ? "selected" : ""}>AUTO (.ws / .hod)</option>` + names.map(nm => {
    const info = mapByName[nm];
    const bk = info ? String(info.backend || "PCOMM").toUpperCase() : "";
    const lbl = info ? `Session ${nm} · Active [${bk}]` : `Session ${nm}`;
    return `<option value="${nm}" ${nm === cur ? "selected" : ""}>${escAttr(lbl)}</option>`;
  }).join("");
  const curPick = pickSel.value || (cur !== "AUTO" ? cur : "A");
  const sessListHtml = names.map(nm => {
    const info = mapByName[nm];
    const bk = info ? ` [${String(info.backend || "PCOMM").toUpperCase()}]` : "";
    return `<option value="${nm}" ${nm === curPick ? "selected" : ""}>${escAttr(`Session ${nm}${bk}`)}</option>`;
  }).join("");
  pickSel.innerHTML = sessListHtml;
  const dbgSel = document.getElementById("dbg-session-sel");
  if (dbgSel) {
    const curDbg = dbgSel.value || curPick;
    dbgSel.innerHTML = names.map(nm => {
      const info = mapByName[nm];
      const bk = info ? ` [${String(info.backend || "PCOMM").toUpperCase()}]` : "";
      return `<option value="${nm}" ${nm === curDbg ? "selected" : ""}>${escAttr(`Session ${nm}${bk}`)}</option>`;
    }).join("");
  }
  onSessionChange();
  if (!silent) {
    if (detectedSessions.length) {
      const bks = Array.from(new Set(detectedSessions.map(s => String(s.backend || "PCOMM").toUpperCase()))).join("/");
      toast(`${detectedSessions.length} sesi 5250 aktif terdeteksi (${bks}).`);
    } else {
      toast(lastSessionScanHint || "Tidak ada sesi PCOMM maupun IBM ACS aktif.", true);
    }
  }
}
function onSessionChange() {
  const nm = (document.getElementById("run-session")?.value || "A").toUpperCase(), info = detectedSessions.find(s => s.name.toUpperCase() === nm), el = document.getElementById("session-title-hint");
  if (!el) return;
  if (nm === "AUTO") { el.textContent = "AUTO mode: meluncurkan profil .ws / .hod baru & mendeteksi PCOMM/ACS serta huruf sesi otomatis (aman untuk Multi-Job paralel)."; el.style.color = "#0ea5e9"; return; }
  if (!info) {
    if (lastSessionScanHint) {
      el.innerHTML = `<span style="color:#d97706;">${escAttr(lastSessionScanHint)}</span>`;
    } else {
      el.textContent = `Session ${nm} belum terdeteksi di PCOMM/ACS (atau akan dibuka otomatis via Launch Emulator .ws/.hod).`;
      el.style.color = "var(--muted)";
    }
    return;
  }
  const bk = String(info.backend || "PCOMM").toUpperCase();
  const isProd = PROD_KEYWORDS.some(k => (info.title || "").toUpperCase().includes(k));
  el.innerHTML = isProd
    ? `<b style="color:#f87171;">PERINGATAN SESI PRODUCTION [${escAttr(bk)}]:</b> ${escAttr(info.title)}`
    : `<span style="color:#10b981;font-weight:700;">[${escAttr(bk)}] Aktif:</span> ${escAttr(info.title || "(terhubung)")}`;
}

function toggleRunSrc() {
  const m = document.querySelector('input[name="runSrc"]:checked').value;
  document.getElementById("run-src-file").style.display = m === "file" ? "block" : "none";
  document.getElementById("run-src-designer").style.display = m === "designer" ? "block" : "none";
  if (m === "designer" && cfgObj) applyHeadersToRunnerUI(cfgObj.headers);
  else if (m === "file") loadRunnerConfigHeaders();
  syncAllButtonStates();
}
function toggleDataModeUI() {
  const useData = !!document.getElementById("run-use-data")?.checked;
  const modeSel = document.getElementById("run-data-mode");
  const dt = modeSel?.value || "excel";
  const fieldsBox = document.getElementById("run-data-fields");
  const noneOutWrap = document.getElementById("run-none-out-wrap");
  if (modeSel) {
    modeSel.disabled = !useData;
    modeSel.style.display = useData ? "inline-block" : "none";
  }
  if (fieldsBox) {
    fieldsBox.classList.toggle("disabled-area", !useData);
    fieldsBox.style.display = useData ? "block" : "none";
  }
  if (noneOutWrap) noneOutWrap.style.display = useData ? "none" : "block";
  const hint = document.getElementById("run-data-hint");
  if (hint) {
    hint.textContent = useData ? `Aktif (mode: ${dt}) — menjalankan [LOOP] baris demi baris (atau Output-Only Excel bila Source kosong).` : "Nonaktif (mode: none) — menjalankan [SETUP] & [END]; opsional bisa isi Output Excel di bawah untuk save:/save_img:.";
    hint.style.color = useData ? "var(--accent)" : "var(--muted)";
  }
  const isExcel = dt === "excel";
  const exOnly = document.getElementById("run-excel-only");
  const nonEx = document.getElementById("run-non-excel-out");
  const prevBtn = document.getElementById("btn-preview-excel");
  const srcLbl = document.getElementById("run-src-label");
  if (exOnly) exOnly.style.display = (useData && isExcel) ? "block" : "none";
  if (nonEx) nonEx.style.display = (useData && !isExcel) ? "block" : "none";
  if (prevBtn) prevBtn.style.display = (useData && isExcel) ? "inline-flex" : "none";
  if (srcLbl) srcLbl.textContent = { excel: "Source Excel File (optional)", csv: "Source CSV File", txt: "Source Text File" }[dt] || "Source File";

  // Dynamically hide data-only execution controls & progress stats when mode is none!
  const bTest1 = document.getElementById("btn-test-1row");
  const bRetry = document.getElementById("btn-retry-failed");
  const statGrid = document.getElementById("run-stat-grid");
  const progWrap = document.getElementById("run-progress-wrap");
  const openOutBtn = document.getElementById("btn-open-excel");
  const noneOutVal = (document.getElementById("run-none-out-path")?.value || "").trim();
  if (bTest1) bTest1.style.display = useData ? "inline-flex" : "none";
  if (bRetry) bRetry.style.display = (useData && isExcel) ? "inline-flex" : "none";
  if (statGrid) statGrid.style.display = useData ? "grid" : "none";
  if (progWrap) progWrap.style.display = useData ? "block" : "none";
  if (openOutBtn) openOutBtn.style.display = (useData || lastKnownOutput || !!noneOutVal) ? "inline-flex" : "none";
  toggleSkipCustomUI();
  syncAllButtonStates();
}
function toggleInplaceUI() { document.getElementById("run-out-wrap").style.display = document.getElementById("run-inplace").checked ? "none" : "block"; }
function toggleSkipCustomUI() {
  const chk = !!document.getElementById("run-skip-done")?.checked;
  const wrap = document.getElementById("run-skip-custom-wrap");
  const cond = (document.getElementById("run-skip-cond")?.value || "value").toLowerCase();
  const valsWrap = document.getElementById("run-skip-vals-wrap");
  if (wrap) wrap.style.display = chk ? "block" : "none";
  if (valsWrap) valsWrap.style.display = (chk && cond === "value") ? "block" : "none";
}

async function loadRunnerConfigHeaders() {
  const p = document.getElementById("run-cfg-select").value; if (!p) return;
  const r = await api("/api/configs/read", { path: p });
  if (r.status === "OK" && r.cfg) applyHeadersToRunnerUI(r.cfg.headers);
}
function applyHeadersToRunnerUI(h) {
  if (!h) return;
  const m = (h.mode || "none").toLowerCase(), active = ["excel", "csv", "txt"].includes(m);
  document.getElementById("run-use-data").checked = active;
  if (active) document.getElementById("run-data-mode").value = m;
  document.getElementById("run-excel-path").value = h.source_path || "";
  document.getElementById("run-out-path").value = h.output_path || "";
  document.getElementById("run-non-excel-out-path").value = h.output_path || "";
  const noneOutEl = document.getElementById("run-none-out-path");
  if (noneOutEl) noneOutEl.value = h.output_path || "";
  document.getElementById("run-session").value = (h.session || "A").toUpperCase();
  const hasSrc = !!String(h.source_path || "").trim();
  const hasOut = !!String(h.output_path || "").trim();
  document.getElementById("run-inplace").checked = (!hasOut) || (hasSrc && (h.source_path || "").toLowerCase() === (h.output_path || "").toLowerCase());
  document.getElementById("run-auto-backup").checked = (h.auto_backup_excel || "yes").toLowerCase() !== "no";
  document.getElementById("run-skip-done").checked = (h.skip_if_done || "no").toLowerCase() === "yes";
  const scEl = document.getElementById("run-skip-cols");
  const sdEl = document.getElementById("run-skip-cond");
  const svEl = document.getElementById("run-skip-vals");
  if (scEl) scEl.value = h.skip_check_cols || "STATUS";
  if (sdEl) sdEl.value = ["value", "not_empty", "has_image", "not_empty_or_image"].includes(String(h.skip_condition || "").toLowerCase()) ? String(h.skip_condition).toLowerCase() : "value";
  if (svEl) svEl.value = h.skip_done_values || "BERHASIL, OK, DONE, SUKSES";
  const rfoEl = document.getElementById("run-retry-failed-only");
  if (rfoEl) rfoEl.checked = (h.retry_failed_only || "no").toLowerCase() === "yes";
  document.getElementById("run-summary-pos").value = h.summary_position || "last";
  document.getElementById("run-start-row").value = h.start_row || "1";
  document.getElementById("run-end-row").value = h.end_row || "0";
  document.getElementById("run-audit-pack").checked = (h.audit_pack || "yes").toLowerCase() === "yes";
  const stChk = document.getElementById("run-screen-trace");
  if (stChk) stChk.checked = ["yes", "on", "true", "1"].includes(String(h.screen_trace || "no").toLowerCase());
  toggleInplaceUI(); toggleSkipCustomUI(); toggleDataModeUI(); onSessionChange();
  if (active && m === "excel" && h.source_path) inspectRunnerExcel(h.source_sheet);
  else { document.getElementById("run-sheet-select").innerHTML = ""; excelMetaCache = null; }
}
async function browseRunnerConfig() {
  const r = await api("/api/browse", { type: "config", title: "Pilih Config" }); if (!r.path) return;
  const sel = document.getElementById("run-cfg-select"), o = document.createElement("option"); o.value = r.path; o.textContent = r.path; o.selected = true; sel.appendChild(o); loadRunnerConfigHeaders();
}
async function openSelectedConfigInDesigner() {
  const p = document.getElementById("run-cfg-select").value;
  if (!p) { toast("Pilih file config terlebih dahulu.", true); return; }
  await loadConfigIntoDesigner(p, false);
  switchTab("designer", document.getElementById("tab-btn-designer"));
}
async function browseRunnerData() {
  const dt = document.getElementById("run-data-mode").value;
  const r = await api("/api/browse", { type: dt, title: `Pilih Sumber (${dt.toUpperCase()})`, initial_dir: document.getElementById("run-excel-path").value });
  if (r.path) { document.getElementById("run-excel-path").value = r.path; if (dt === "excel") inspectRunnerExcel(); }
}
async function browseRunnerOutput() { const r = await api("/api/browse", { type: "excel", mode: "save", title: "File Output Excel", default_name: "report.xlsx" }); if (r.path) { document.getElementById("run-out-path").value = r.path; syncAllButtonStates(); } }
async function browseRunnerNoneOutput() { const r = await api("/api/browse", { type: "excel", mode: "save", title: "File Output Excel (Mode None)", default_name: "hasil.xlsx" }); if (r.path) { document.getElementById("run-none-out-path").value = r.path; syncAllButtonStates(); } }
async function browseRunnerOutputNonExcel() { const r = await api("/api/browse", { type: "data", mode: "save", title: "File Output", default_name: "output.txt" }); if (r.path) document.getElementById("run-non-excel-out-path").value = r.path; }

async function inspectRunnerExcel(preferSheet = "") {
  const p = document.getElementById("run-excel-path").value.trim(), sel = document.getElementById("run-sheet-select");
  if (!p || document.getElementById("run-data-mode").value !== "excel") { sel.innerHTML = ""; excelMetaCache = null; return; }
  const info = await api("/api/excel/info", { path: p });
  if (info.status !== "OK") { sel.innerHTML = `<option value="">(${escAttr(info.msg)})</option>`; excelMetaCache = null; syncAllButtonStates(); return; }
  excelMetaCache = info;
  const chosen = preferSheet && info.sheets.includes(preferSheet) ? preferSheet : info.default_sheet;
  sel.innerHTML = info.sheets.map(n => `<option value="${escAttr(n)}" ${n === chosen ? "selected" : ""}>${escAttr(n)} (${info.rows_by_sheet[n] || 0} rows)</option>`).join("");
  updateExcelColsFromSelectedSheet();
  syncAllButtonStates();
}
function updateExcelColsFromSelectedSheet() {
  const sh = document.getElementById("run-sheet-select").value;
  excelColsCache = (excelMetaCache?.columns_by_sheet?.[sh]) || [];
  const dl = document.getElementById("run-skip-cols-list");
  if (dl) dl.innerHTML = excelColsCache.map(c => `<option value="${escAttr(c)}"></option>`).join("");
}
function openExcelPreviewModal() {
  if (!excelMetaCache) { toast("Pilih file Excel yang valid terlebih dahulu.", true); return; }
  const sh = document.getElementById("run-sheet-select").value || excelMetaCache.default_sheet;
  const cols = excelMetaCache.columns_by_sheet[sh] || [], rows = excelMetaCache.preview_by_sheet[sh] || [], hints = excelMetaCache.hints_by_sheet[sh] || [];
  document.getElementById("preview-hints").innerHTML = hints.length ? hints.map(h => `<div style="padding:6px 9px;border-radius:6px;margin-top:5px;background:rgba(245,158,11,.15);border-left:3px solid var(--amber);color:#fde68a;">${escAttr(h)}</div>`).join("") : '<div style="padding:6px 9px;border-radius:6px;margin-top:5px;background:rgba(16,185,129,.15);border-left:3px solid var(--accent);color:#6ee7b7;">Format 5 baris pertama bersih.</div>';
  document.getElementById("preview-table-wrap").innerHTML = `<table style="width:100%;border-collapse:collapse;font-size:12px;"><thead><tr><th style="padding:6px;border-bottom:1px solid var(--border);color:var(--muted);">#</th>${cols.map(c => `<th style="padding:6px;border-bottom:1px solid var(--border);color:var(--muted);">${escAttr(c)}</th>`).join("")}</tr></thead><tbody>` +
    rows.map((r, i) => `<tr><td style="padding:6px;border-bottom:1px solid var(--border-soft);">${i + 1}</td>${r.map(v => `<td style="padding:6px;border-bottom:1px solid var(--border-soft);">${escAttr(v)}</td>`).join("")}</tr>`).join("") + "</tbody></table>";
  openModal("preview-modal");
}

function buildCurrentRunnerJob(testOneRow = false, retryFailedOnly = false) {
  const srcMode = document.querySelector('input[name="runSrc"]:checked').value;
  const useData = document.getElementById("run-use-data").checked, dt = document.getElementById("run-data-mode").value;
  const srcPath = document.getElementById("run-excel-path").value.trim();
  const selSess = document.getElementById("run-session").value;
  const wantRetryFailed = retryFailedOnly || !!document.getElementById("run-retry-failed-only")?.checked;
  const wantTrace = !!document.getElementById("run-screen-trace")?.checked;
  const overrides = { session: selSess, audit_pack: document.getElementById("run-audit-pack").checked ? "yes" : "no", audit_pack_zip: "yes", screen_trace: wantTrace ? "yes" : "no", retry_failed_only: wantRetryFailed ? "yes" : "no" };
  if (String(selSess).toUpperCase() === "AUTO") overrides.auto_launch = "yes";
  if (!useData) {
    const noneOut = (document.getElementById("run-none-out-path")?.value || "").trim();
    Object.assign(overrides, {
      mode: "none", source_path: "", source_sheet: "",
      output_path: noneOut,
      generate_summary_sheet: noneOut ? "yes" : "no",
      retry_failed_only: "no"
    });
    if (!noneOut) overrides.output_sheet = "";
  } else {
    overrides.mode = dt; overrides.source_path = srcPath;
    if (dt === "excel") {
      const sh = document.getElementById("run-sheet-select").value, inp = document.getElementById("run-inplace").checked;
      const outPath = inp ? srcPath : (document.getElementById("run-out-path").value.trim() || srcPath);
      if (!srcPath && !outPath) { toast("File sumber maupun output Excel masih kosong!", true); return null; }
      const sr = Math.max(1, parseInt(document.getElementById("run-start-row").value || "1", 10));
      const er = testOneRow ? sr : Math.max(0, parseInt(document.getElementById("run-end-row").value || "0", 10));
      Object.assign(overrides, {
        source_sheet: srcPath ? sh : "", output_path: outPath,
        skip_if_done: (testOneRow || wantRetryFailed) ? "no" : (document.getElementById("run-skip-done").checked ? "yes" : "no"),
        skip_check_cols: (document.getElementById("run-skip-cols")?.value || "STATUS").trim() || "STATUS",
        skip_condition: (document.getElementById("run-skip-cond")?.value || "value").trim() || "value",
        skip_done_values: (document.getElementById("run-skip-vals")?.value || "BERHASIL, OK, DONE, SUKSES").trim() || "BERHASIL, OK, DONE, SUKSES",
        auto_backup_excel: document.getElementById("run-auto-backup").checked ? "yes" : "no",
        summary_position: document.getElementById("run-summary-pos").value, start_row: String(sr), end_row: String(er)
      });
      if (inp && srcPath) overrides.output_sheet = sh;
    } else {
      if (!srcPath) { toast("File sumber data kosong!", true); return null; }
      Object.assign(overrides, { source_sheet: "", output_path: document.getElementById("run-non-excel-out-path").value.trim(), output_sheet: "", skip_if_done: "no" });
      if (testOneRow) { overrides.start_row = "1"; overrides.end_row = "1"; }
    }
  }
  const job = { overrides };
  if (srcMode === "designer") {
    job.name = (cfgObj?.name || "Config_Designer").trim();
    job.config_text = getCurrentDesignerConfigText();
  } else {
    job.config_path = document.getElementById("run-cfg-select").value;
    job.name = (job.config_path || "config").split(/[\\/]/).pop().replace(/\.txt$/i, "");
  }
  return job;
}

async function runPreflightCheck() {
  if (document.querySelector('input[name="runSrc"]:checked')?.value === "designer") await syncCodePreviewNow();
  const job = buildCurrentRunnerJob(false); if (!job) return;
  const r = await api("/api/validate", job);
  showSafetyGateModal(r, r.excel_locked ? "Excel Sedang Dibuka — Tutup Dahulu!" : "Hasil Pre-Flight Safety Gate");
}

function checkProductionGate(sessionName) {
  const info = detectedSessions.find(s => s.name.toUpperCase() === sessionName.toUpperCase());
  if (info && PROD_KEYWORDS.some(k => (info.title || "").toUpperCase().includes(k))) {
    return confirm(`PERINGATAN SAFETY GATE PRODUCTION!\n\nSesi ${sessionName} terdeteksi layar:\n"${info.title}"\n\nApakah Anda YAKIN ingin menjalankan bot pada sesi ini?`);
  }
  return true;
}

async function startRunner(testOneRow = false, retryFailedOnly = false) {
  if (document.querySelector('input[name="runSrc"]:checked')?.value === "designer") await syncCodePreviewNow();
  const job = buildCurrentRunnerJob(testOneRow, retryFailedOnly); if (!job) return;
  if (job.overrides.session.toUpperCase() !== "AUTO" && busySessionsSet.has(job.overrides.session.toUpperCase())) {
    toast(`Sesi PC5250 ${job.overrides.session} sedang dipakai job aktif. Pilih sesi lain (B/C/D) untuk Multi-Job paralel!`, true);
    return;
  }
  if (!checkProductionGate(job.overrides.session)) return;

  const val = await api("/api/validate", job);
  if (!val.ok) {
    playBeep("error");
    if (val.excel_locked) {
      toast("FILE EXCEL SEDANG DIBUKA! Tutup file Excel dahulu sebelum menjalankan program.", true);
      showSafetyGateModal(val, "Excel Sedang Dibuka — Proses Dibatalkan");
    } else {
      toast("Pre-Flight Safety Gate menemukan masalah! Perbaiki sebelum menjalankan.", true);
      showSafetyGateModal(val, "Pre-Flight Safety Gate — Proses Dibatalkan");
    }
    return;
  }

  const res = await api("/api/runner/start", { jobs: [job] });
  if (res.status !== "OK") {
    playBeep("error");
    if (res.errors && res.errors.length) {
      showSafetyGateModal(res, res.excel_locked ? "Excel Sedang Dibuka — Proses Dibatalkan" : "Gagal Memulai Config");
    }
    toast("GAGAL: " + (res.msg || "Tidak bisa memulai."), true);
    return;
  }
  toast(testOneRow ? `Menjalankan TEST 1 BARIS di Sesi ${job.overrides.session}...` : `Menjalankan '${job.name}' di Sesi ${job.overrides.session}...`);
  pollRunnerStatus();
}

async function addCurrentToQueue() {
  if (document.querySelector('input[name="runSrc"]:checked')?.value === "designer") await syncCodePreviewNow();
  const j = buildCurrentRunnerJob(false); if (!j) return;
  batchQueue.push(j); renderQueue(); toast(`'${j.name}' masuk antrean (${batchQueue.length}).`);
}
function renderQueue() {
  document.getElementById("queue-card").style.display = batchQueue.length ? "block" : "none";
  document.getElementById("q-count").textContent = batchQueue.length;
  document.getElementById("queue-list").innerHTML = batchQueue.map((j, i) => `<div class="queue-item"><span><b>${i + 1}.</b> ${escAttr(j.name)} <span style="color:var(--muted)">(Session ${j.overrides.session}, ${j.overrides.mode.toUpperCase()})</span></span><button class="btn btn-sm btn-danger" onclick="batchQueue.splice(${i},1);renderQueue()">&#10005;</button></div>`).join("");
  syncAllButtonStates();
}
async function startBatchQueue(parallel = false) {
  if (!batchQueue.length) return;
  const uniqQueueSessions = [...new Set(batchQueue.map(j => String(j.overrides?.session || "A").toUpperCase()))];
  for (const sName of uniqQueueSessions) {
    if (!checkProductionGate(sName)) return;
  }
  const res = await api("/api/runner/start", { jobs: batchQueue, stop_on_error: true, parallel: !!parallel });
  if (res.status !== "OK") {
    playBeep("error");
    if (res.errors && res.errors.length) {
      showSafetyGateModal(res, res.excel_locked ? "Excel Sedang Dibuka — Antrean Dibatalkan" : "Antrean Gagal Validasi Safety Gate");
    }
    toast("GAGAL ANTREAN: " + (res.msg || "Cek detail validasi."), true);
    return;
  }
  toast(`Menjalankan ${batchQueue.length} config (${parallel ? "Paralel Multi-Sesi" : "Berurutan"})...`);
  pollRunnerStatus();
}

function toggleSchedule() {
  const btn = document.getElementById("btn-schedule"), hint = document.getElementById("schedule-hint");
  if (scheduleTimer) { clearInterval(scheduleTimer); scheduleTimer = null; btn.textContent = "Set Timer"; btn.className = "btn btn-sm"; hint.innerHTML = "Untuk jadwal permanen banyak workflow, gunakan sub-tab <b>Scheduler</b>."; syncAllButtonStates(); return; }
  const hm = document.getElementById("run-schedule-time").value; if (!hm) { toast("Pilih jam mulai dulu.", true); return; }
  scheduleTargetHM = hm; btn.textContent = "Cancel Timer"; btn.className = "btn btn-sm btn-amber";
  hint.innerHTML = `<b style="color:#fbbf24;">Menunggu pukul ${hm} untuk mulai otomatis... (Untuk jadwal permanen banyak config, buka Tab 3. Monitoring)</b>`;
  scheduleTimer = setInterval(() => {
    const now = new Date(), cur = String(now.getHours()).padStart(2, "0") + ":" + String(now.getMinutes()).padStart(2, "0");
    if (cur === scheduleTargetHM) { clearInterval(scheduleTimer); scheduleTimer = null; btn.textContent = "Set Timer"; btn.className = "btn btn-sm"; hint.textContent = `Triggered automatically at ${hm}.`; syncAllButtonStates(); batchQueue.length ? startBatchQueue(false) : startRunner(false); }
  }, 1000);
}

let currentPausedState = false, lastKnownOutput = "", lastKnownAudit = "", lastKnownTrace = "", lastSummaryText = "", lastSummaryFile = "";
async function togglePauseRunner(jobId = null, explicitPause = null) {
  if (pauseInFlight) return;
  pauseInFlight = true;
  try {
    const wantPause = explicitPause !== null ? !!explicitPause : !currentPausedState;
    const r = await api("/api/runner/pause", { pause: wantPause, job_id: jobId || undefined });
    if (r.status === "OK") {
      if (!jobId) currentPausedState = !!r.paused;
      toast(r.paused ? "Pause diminta — berhenti tepat sebelum aksi berikutnya..." : "Melanjutkan eksekusi...");
    } else {
      toast("GAGAL PAUSE: " + (r.msg || "Proses tidak aktif."), true);
    }
  } finally {
    pauseInFlight = false;
    pollRunnerStatus();
    if (activeMainTab === "monitor") refreshMonitorOverview();
  }
}
async function stopRunner(jobId = null) {
  await api("/api/runner/stop", { job_id: jobId || undefined });
  toast("Sinyal STOP DARURAT dikirim.");
  setTimeout(() => { pollRunnerStatus(); if (activeMainTab === "monitor") refreshMonitorOverview(); }, 350);
}
async function stopAllJobs() {
  if (!confirm("Hentikan SEMUA job RPA yang sedang berjalan?")) return;
  const r = await api("/api/runner/stop", { all: true });
  toast(`Sinyal STOP dikirim ke ${r.stopped || 0} job aktif.`);
  setTimeout(() => { pollRunnerStatus(); refreshMonitorOverview(); }, 350);
}
async function openQuickPath(kind) { const useData = !!document.getElementById("run-use-data")?.checked; const uiOut = useData ? (document.getElementById("run-out-path")?.value.trim() || document.getElementById("run-excel-path")?.value.trim()) : (document.getElementById("run-none-out-path")?.value.trim() || ""); const p = kind === "excel" ? (lastKnownOutput || uiOut) : (lastKnownAudit || "logs"); const r = await api("/api/open_path", { path: p }); if (r.status !== "OK") toast(r.msg, true); }
async function copyLastSummaryText(explicitText = null) {
  const txt = String(explicitText || lastSummaryText || "").trim();
  if (!txt) { toast("Belum ada summary text. Jalankan workflow dulu.", true); return; }
  try {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      await navigator.clipboard.writeText(txt);
    } else {
      const ta = document.createElement("textarea");
      ta.value = txt;
      ta.style.position = "fixed"; ta.style.left = "-9999px";
      document.body.appendChild(ta); ta.select();
      document.execCommand("copy");
      document.body.removeChild(ta);
    }
    toast("Summary text disalin — siap tempel ke body email.");
  } catch (e) {
    toast("Gagal menyalin summary text: " + (e.message || e), true);
  }
}

function setLogFilter(mode, btn) { activeLogFilter = mode; document.querySelectorAll(".btn-flt").forEach(b => b.classList.remove("active")); if (btn) btn.classList.add("active"); renderFilteredLogs(); }
function clearLogView() { lastRunnerLogs = []; document.getElementById("run-logs").innerHTML = ""; }
function renderFilteredLogs() {
  const q = (document.getElementById("log-search-input")?.value || "").trim().toLowerCase();
  const box = document.getElementById("run-logs");
  const lines = lastRunnerLogs.filter(l => {
    const lo = l.toLowerCase();
    if (activeLogFilter === "err" && !(lo.includes("[fatal") || lo.includes("[error") || lo.includes("[warn") || lo.includes("[gagal") || lo.includes("[snap error") || lo.includes("[emergency"))) return false;
    if (activeLogFilter === "prog" && !(lo.includes("[progress") || lo.includes("[skip done") || lo.includes("selesai:") || lo.includes("[studio]") || lo.includes("[audit pack]"))) return false;
    if (q && !lo.includes(q)) return false;
    return true;
  });
  const html = lines.map(l => {
    const safe = l.replace(/&/g, "&amp;").replace(/</g, "&lt;");
    if (safe.includes("[FATAL") || safe.includes("[ERROR") || safe.includes("[GAGAL") || safe.includes("[EMERGENCY") || safe.includes("[SNAP ERROR]")) return `<div class="log-err">${safe}</div>`;
    if (safe.includes("[WARN") || safe.includes("[PAUSE") || safe.includes("[STOP]")) return `<div class="log-warn">${safe}</div>`;
    if (safe.includes("BERHASIL") || safe.includes("SELESAI:") || safe.includes("[AUDIT PACK]")) return `<div class="log-ok">${safe}</div>`;
    if (safe.includes("[OIA READY]") || safe.includes("[BACKUP]") || safe.includes("[SUBFILE]")) return `<div class="log-info">${safe}</div>`;
    return `<div>${safe}</div>`;
  }).join("");
  box.innerHTML = html;
  box.scrollTop = box.scrollHeight;
  const dbgDrawer = document.getElementById("dbg-log-drawer");
  if (dbgDrawer && !dbgDrawer.dataset.fromDebug && html) { dbgDrawer.innerHTML = html; dbgDrawer.scrollTop = dbgDrawer.scrollHeight; }
}

function fmtEta(sec, rpm) { if (!rpm) return "-"; const m = Math.floor(sec / 60), s = sec % 60; return `${m > 0 ? m + "m " : ""}${s}s (${rpm}/m)`; }
function applyDebugCardHighlight(rawPath) {
  const norm = normalizeDebugPathToSection(rawPath);
  if (norm === currentDebugHitPath) return;
  currentDebugHitPath = norm;
  // Auto-switch section tab in Debug Workbench when execution enters another section/sub!
  if (designerWorkspaceMode === "debug" && norm) {
    const mSec = norm.match(/^(setup|loop|end|on_error|sub:[^\[.]+)/);
    if (mSec && mSec[1] !== activeSection) {
      activeSection = mSec[1];
    }
    renderDebugWorkbench();
    const rowHit = document.querySelector(`#dbg-step-list .dbg-row[data-epath="${CSS.escape(norm)}"]`);
    if (rowHit) rowHit.scrollIntoView({ behavior: "smooth", block: "center" });
    return;
  }
  document.querySelectorAll(".step-card.is-bp-hit, .dbg-row.is-bp-hit").forEach(el => el.classList.remove("is-bp-hit"));
  if (!norm) return;
  const hitEl = document.querySelector(`.step-card[data-epath="${CSS.escape(norm)}"]`);
  if (hitEl) {
    hitEl.classList.add("is-bp-hit");
    hitEl.scrollIntoView({ behavior: "smooth", block: "center" });
  }
}

async function pollRunnerStatus() {
  clearTimeout(runnerPollTimer);
  const st = await api("/api/runner/status");
  if (st.status === "ERROR") return;

  const jobsArr = st.jobs || [];
  lastMonJobsArr = jobsArr;
  busySessionsMap = st.busy_sessions_map || {};
  busySessionsSet = new Set(jobsArr.filter(j => j.running && j.session && j.session !== "AUTO").map(j => String(j.session).toUpperCase()));
  const activeCnt = Number(st.active_count || 0);
  isRunnerActive = activeCnt > 0;
  primaryJobRunning = !!st.running;
  currentPausedState = !!st.paused;
  lastKnownOutput = st.last_output_path || lastKnownOutput;
  lastKnownAudit = st.last_audit_pack || lastKnownAudit;
  if (st.last_trace_file) lastKnownTrace = st.last_trace_file;
  if (st.summary_text) lastSummaryText = st.summary_text;
  if (st.summary_file) lastSummaryFile = st.summary_file;

  const navB = document.getElementById("nav-mon-badge");
  if (navB) {
    navB.style.display = activeCnt > 0 ? "inline-block" : "none";
    navB.textContent = String(activeCnt);
  }

  document.getElementById("st-prog").textContent = `${st.current_row} / ${st.total_rows}`;
  document.getElementById("st-ok").textContent = st.success_count;
  document.getElementById("st-fail").textContent = st.fail_count;
  document.getElementById("st-skip").textContent = st.skip_count;
  document.getElementById("st-eta").textContent = st.running ? fmtEta(st.eta_sec, st.speed_rpm) : "-";
  document.getElementById("st-bar").style.width = (st.total_rows > 0 ? Math.min(100, Math.round((st.current_row / st.total_rows) * 100)) : 0) + "%";

  const gDone = Number(st.global_step_done || 0);
  const gTot = Number(st.global_step_total || 0);
  const gExec = Number(st.executed_steps || 0);
  const gPct = gTot > 0 ? Math.min(100, Math.round((gDone / gTot) * 100)) : (gExec > 0 ? 100 : 0);
  const stepSecEl = document.getElementById("st-step-sec");
  const stepProgEl = document.getElementById("st-step-prog");
  const stepExecEl = document.getElementById("st-step-exec");
  const stepLblEl = document.getElementById("st-step-lbl");
  const stepBarEl = document.getElementById("st-step-bar");
  const copySumBtn = document.getElementById("btn-copy-summary");
  if (stepSecEl) {
    stepSecEl.textContent = st.step_section || (st.running ? "RUN" : (gExec > 0 ? "DONE" : "STEP"));
    stepSecEl.className = st.running ? "badge cyan" : (gExec > 0 ? "badge" : "badge muted");
  }
  if (stepProgEl) stepProgEl.textContent = `${gDone} / ${gTot} (${gPct}%)`;
  if (stepExecEl) stepExecEl.textContent = String(gExec);
  if (stepLblEl) {
    const lblTxt = st.running
      ? (st.step_label || "Running...")
      : (gExec > 0 ? `Completed (${gExec} steps executed)` : "Idle");
    stepLblEl.textContent = lblTxt;
    stepLblEl.title = lblTxt;
  }
  if (stepBarEl) stepBarEl.style.width = gPct + "%";
  if (copySumBtn) copySumBtn.disabled = !lastSummaryText;
  const trBtn = document.getElementById("btn-view-trace");
  if (trBtn) trBtn.disabled = !lastKnownTrace;

  const qInfo = st.queue_total > 1 ? ` [Antrean ${st.queue_index}/${st.queue_total}: ${st.queue_name}]` : "";
  const multiInfo = activeCnt > 1 ? ` | Total ${activeCnt} Job Aktif` : "";
  document.getElementById("st-state").textContent = st.running
    ? (st.paused ? `Status: DIJEDA (PAUSED)${qInfo}${multiInfo}` : `Status: ${st.status_badge || "BERJALAN"}${qInfo} (Sesi ${st.session || "A"}, mulai ${st.started_at})${multiInfo}`)
    : `Status: SELESAI (exit: ${st.exit_code ?? "-"})${multiInfo}`;

  const pBtn = document.getElementById("btn-pause-run");
  pBtn.innerHTML = st.paused ? "&#9654; Resume" : "&#10074;&#10074; Pause";
  pBtn.className = st.paused ? "btn btn-primary" : "btn btn-amber";
  syncAllButtonStates();
  if (activeMainTab === "run" && activeRunSubTab === "multijob") renderMultiJobRows();

  // Debug Multi-BP bar sync
  const dj = st.debug_job;
  const dbgBadge = document.getElementById("dbg-state-badge");
  const dbgLast = document.getElementById("dbg-last-line");
  const dbgPause = document.getElementById("btn-dbg-pause");
  const dbgStop = document.getElementById("btn-dbg-stop");
  const dbgCont = document.getElementById("btn-dbg-continue");
  const dbgStep = document.getElementById("btn-dbg-step");
  if (dbgBadge && dj) {
    const prevDbgRun = wasDebugJobRunning;
    wasDebugJobRunning = !!dj.running;
    activeDebugJobId = dj.job_id || activeDebugJobId;
    const finishedJustNow = !dj.running && dj.job_id && dj.job_id !== lastRefreshedDebugJobId && (prevDbgRun || dj.job_id === activeDebugJobId);
    if (finishedJustNow) {
      lastRefreshedDebugJobId = dj.job_id;
      if (activeMainTab === "designer") {
        setTimeout(() => { if (!isRunnerActive) refreshScreenAfterPlay(); }, 220);
      }
    }
    const dState = dj.debug_state || {};
    const isBpPaused = !!(dj.running && dState.paused);
    dbgBadge.textContent = isBpPaused ? "BREAKPOINT PAUSED" : (dj.running ? (dj.paused ? "PAUSED" : "RUNNING") : "DONE");
    dbgBadge.className = isBpPaused ? "badge warn" : ((dj.running && !dj.paused) ? "badge cyan" : "badge");
    if (isBpPaused) {
      dbgLast.textContent = `Stopped at ${normalizeDebugPathToSection(dState.path)} (${dState.type}${dState.summary ? ": " + dState.summary : ""}) — Continue (F5) / Step Over (F10)`;
      applyDebugCardHighlight(dState.path);
    } else {
      const djGDone = Number(dj.global_step_done || 0);
      const djGTot = Number(dj.global_step_total || 0);
      const djGExec = Number(dj.executed_steps || 0);
      const djStepPrefix = djGTot > 0 ? `[Step ${djGDone}/${djGTot} · Exec:${djGExec}] ` : (djGExec > 0 ? `[Exec:${djGExec}] ` : "");
      const lastLogLine = (dj.logs && dj.logs.length) ? dj.logs[dj.logs.length - 1] : (dj.step_label || "Done.");
      dbgLast.textContent = djStepPrefix + lastLogLine;
      if (!dj.running) applyDebugCardHighlight("");
    }
    dbgLast.title = dbgLast.textContent;
    if (dbgCont) { dbgCont.disabled = !isBpPaused; dbgCont.style.display = isBpPaused ? "inline-flex" : "none"; }
    if (dbgStep) { dbgStep.disabled = !isBpPaused; dbgStep.style.display = isBpPaused ? "inline-flex" : "none"; }
    if (dbgPause) {
      dbgPause.disabled = !dj.running || pauseInFlight;
      dbgPause.style.display = dj.running ? "inline-flex" : "none";
      dbgPause.innerHTML = dj.paused ? "&#9654; Resume" : "&#10074;&#10074; Pause";
    }
    if (dbgStop) { dbgStop.disabled = !dj.running; dbgStop.style.display = dj.running ? "inline-flex" : "none"; }
    if (isBpPaused || (!dj.running && dj.scope === "debug")) {
      if (dState.vars && typeof dState.vars === "object") {
        updateWorkbenchVarsFromObject(dState.vars);
        const vb = document.getElementById("btn-dbg-vars"); if (vb) vb.textContent = `Vars (${Object.keys(dState.vars).length})`;
      } else {
        const vr = await api("/api/debug/vars");
        updateWorkbenchVarsFromObject(vr.vars || {});
        const vb = document.getElementById("btn-dbg-vars"); if (vb) vb.textContent = `Vars (${Object.keys(vr.vars || {}).length})`;
      }
    }
    // Sync Dedicated Debug Workbench controls, live 5250 screen & log
    const wbBadge = document.getElementById("wb-state-badge");
    const wbLine = document.getElementById("wb-status-line");
    const wbCont = document.getElementById("btn-wb-continue");
    const wbStep = document.getElementById("btn-wb-step");
    const wbPause = document.getElementById("btn-wb-pause");
    const wbStop = document.getElementById("btn-wb-stop");
    const wbStart = document.getElementById("btn-wb-start");
    if (wbBadge) {
      wbBadge.textContent = isBpPaused ? "BREAKPOINT PAUSED" : (dj.running ? (dj.paused ? "PAUSED" : "RUNNING") : "DONE");
      wbBadge.className = isBpPaused ? "badge warn" : ((dj.running && !dj.paused) ? "badge cyan" : "badge");
      if (wbLine) wbLine.textContent = dbgLast.textContent;
      if (wbCont) wbCont.disabled = !isBpPaused;
      if (wbStep) wbStep.disabled = !isBpPaused;
      if (wbPause) {
        wbPause.style.display = dj.running ? "inline-flex" : "none";
        wbPause.disabled = !dj.running || pauseInFlight;
        wbPause.innerHTML = dj.paused ? "&#9654; Resume" : "&#10074;&#10074; Pause";
      }
      if (wbStop) wbStop.disabled = !dj.running;
      if (wbStart) wbStart.disabled = !!dj.running;
    }
    if (Array.isArray(dState.screen_lines) && dState.screen_lines.length) {
      renderWorkbenchScreen(dState.screen_lines, dState.timestamp || "");
    }
    const wbLogBox = document.getElementById("wb-pane-log");
    const dbgDrawer = document.getElementById("dbg-log-drawer");
    if (Array.isArray(dj.logs)) {
      const dbgHtml = dj.logs.map(l => {
        const safe = l.replace(/&/g, "&amp;").replace(/</g, "&lt;");
        if (safe.includes("[FATAL") || safe.includes("[ERROR") || safe.includes("[GAGAL")) return `<div class="log-err">${safe}</div>`;
        if (safe.includes("[BREAKPOINT]") || safe.includes("[WARN") || safe.includes("[PAUSE")) return `<div class="log-warn">${safe}</div>`;
        if (safe.includes("[MONITOR]")) return `<div class="log-info">${safe}</div>`;
        if (safe.includes("SELESAI:") || safe.includes("BERHASIL") || safe.includes("[OK]")) return `<div class="log-ok">${safe}</div>`;
        return `<div>${safe}</div>`;
      }).join("");
      if (wbLogBox) {
        wbLogBox.innerHTML = dbgHtml;
        wbLogBox.scrollTop = wbLogBox.scrollHeight;
      }
      if (dbgDrawer) {
        dbgDrawer.dataset.fromDebug = dj.logs.length ? "1" : "";
        dbgDrawer.innerHTML = dbgHtml || '<div style="color:var(--muted);">No logs yet.</div>';
        dbgDrawer.scrollTop = dbgDrawer.scrollHeight;
      }
    }
  }

  if (st.alert_seq > lastAlertSeqSeen) { lastAlertSeqSeen = st.alert_seq; playBeep(st.alert_kind); }
  lastRunnerLogs = st.logs || []; renderFilteredLogs();
  if (activeMainTab === "monitor") renderMonitorJobsFromList(jobsArr);
  if (activeCnt > 0 || activeMainTab === "monitor") {
    runnerPollTimer = setTimeout(pollRunnerStatus, activeCnt > 0 ? 550 : 2500);
  }
}

/* ==================== TAB 3: MONITORING, MULTI-JOB & MULTI-SCHEDULER ==================== */
function fmtDurSec(sec) {
  const s = Math.max(0, Math.floor(Number(sec || 0)));
  const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), r = s % 60;
  if (h > 0) return `${h}j ${m}m ${r}d`;
  if (m > 0) return `${m}m ${r}d`;
  return `${r}d`;
}

function getConfigMetaByPath(path) {
  return configFilesList.find(c => c.path === path) || null;
}

function makeMultiJobRowFromConfig(cfgPath, fallbackSess = "A") {
  const meta = getConfigMetaByPath(cfgPath);
  return {
    config_path: cfgPath || "",
    session: meta?.session || fallbackSess,
    mode_override: "default", // "default" | "none" | "excel" | "csv" | "txt"
    source_path: meta?.source_path || ""
  };
}

function ensureMultiJobInit() {
  if (!multiJobRows.length) {
    const firstCfg = configFilesList[0]?.path || "";
    multiJobRows = [makeMultiJobRowFromConfig(firstCfg, "A")];
  }
  renderMultiJobRows();
}

function addMultiJobRow() {
  const used = new Set(multiJobRows.map(r => r.session));
  const nextSess = ["A", "B", "C", "D", "E", "F", "G", "H"].find(s => !used.has(s)) || "A";
  const nextCfg = configFilesList[multiJobRows.length % Math.max(1, configFilesList.length)]?.path || "";
  const row = makeMultiJobRowFromConfig(nextCfg, nextSess);
  row.session = nextSess;
  multiJobRows.push(row);
  renderMultiJobRows();
}

function onMultiJobConfigChange(idx, newPath) {
  const meta = getConfigMetaByPath(newPath);
  multiJobRows[idx].config_path = newPath;
  if (meta) {
    multiJobRows[idx].source_path = meta.source_path || "";
  }
  renderMultiJobRows();
}

async function browseMultiJobData(idx) {
  const r = multiJobRows[idx]; if (!r) return;
  const meta = getConfigMetaByPath(r.config_path);
  const effMode = r.mode_override === "default" ? (meta?.mode || "excel") : r.mode_override;
  const bType = ["excel", "csv", "txt"].includes(effMode) ? effMode : "data";
  const res = await api("/api/browse", { type: bType, title: "Pilih File Sumber Data", initial_dir: r.source_path || "data" });
  if (res.path) {
    r.source_path = res.path;
    if (r.mode_override === "default" && (meta?.mode || "none") === "none") {
      r.mode_override = res.path.toLowerCase().endsWith(".csv") ? "csv" : (res.path.toLowerCase().endsWith(".txt") ? "txt" : "excel");
    }
    renderMultiJobRows();
  }
}

function renderMultiJobRows() {
  const wrap = document.getElementById("mj-rows-wrap");
  if (!wrap) return;
  if (!multiJobRows.length) {
    wrap.innerHTML = '<div class="hint" style="padding:12px;text-align:center;">Klik <b>+ Tambah Baris Config</b> untuk menambah daftar job.</div>';
    return;
  }
  const cfgOpts = (cur) => configFilesList.length
    ? configFilesList.map(c => `<option value="${escAttr(c.path)}" ${c.path === cur ? "selected" : ""}>${escAttr(c.label)}</option>`).join("")
    : '<option value="">(configs\\ is empty)</option>';
  const sessOpts = (cur) => `<option value="AUTO" ${cur === "AUTO" ? "selected" : ""}>AUTO (.ws)</option>` +
    ["A", "B", "C", "D", "E", "F", "G", "H"].map(s => `<option value="${s}" ${s === cur ? "selected" : ""}>Session ${s}</option>`).join("");

  wrap.innerHTML = multiJobRows.map((r, i) => {
    const meta = getConfigMetaByPath(r.config_path);
    const savedMode = (meta?.mode || "none").toLowerCase();
    const effMode = r.mode_override === "default" ? savedMode : r.mode_override;
    const needsFile = ["excel", "csv", "txt"].includes(effMode);
    const rowBusy = r.session !== "AUTO" && busySessionsSet.has(String(r.session || "").toUpperCase());
    const busyInfo = rowBusy ? (busySessionsMap[String(r.session).toUpperCase()] || {}) : null;
    const savedBadge = savedMode === "none"
      ? `<span class="badge muted" style="font-size:10px;">Default: NONE</span>`
      : `<span class="badge cyan" style="font-size:10px;">Default: ${escAttr(savedMode.toUpperCase())} &middot; ${escAttr(meta?.source_path || "(empty)")}</span>`;
    return `<div class="mj-row-card">
      <div class="row" style="flex-wrap:wrap;gap:8px;">
        <b style="color:var(--accent);min-width:20px;">#${i + 1}</b>
        <select style="flex:1;min-width:190px;" onchange="onMultiJobConfigChange(${i}, this.value)">${cfgOpts(r.config_path)}</select>
        <select style="width:118px;" onchange="multiJobRows[${i}].session=this.value;renderMultiJobRows()" title="Sesi PC5250 target atau AUTO (.ws) untuk buka emulator baru otomatis">${sessOpts(r.session)}</select>
        <select style="width:112px;" onchange="multiJobRows[${i}].mode_override=this.value;renderMultiJobRows()" title="Override mode data: Default = ikut isi config | None = tanpa data | Excel/CSV/Text">
          <option value="default" ${r.mode_override === "default" ? "selected" : ""}>Default</option>
          <option value="none" ${r.mode_override === "none" ? "selected" : ""}>None</option>
          <option value="excel" ${r.mode_override === "excel" ? "selected" : ""}>Excel</option>
          <option value="csv" ${r.mode_override === "csv" ? "selected" : ""}>CSV</option>
          <option value="txt" ${r.mode_override === "txt" ? "selected" : ""}>Text</option>
        </select>
        <button class="btn btn-sm btn-danger" onclick="multiJobRows.splice(${i},1);renderMultiJobRows()" title="Remove row">&#10005;</button>
      </div>
      ${rowBusy ? `<div class="busy-banner" style="display:block;margin-top:0;">Session ${escAttr(r.session)} is currently busy (${escAttr(busyInfo?.name || "Active Job")}). Choose another session or AUTO.</div>` : ""}
      <div class="row" style="justify-content:space-between;flex-wrap:wrap;gap:8px;">
        ${savedBadge}
        ${needsFile ? `<div class="row" style="flex:1;min-width:240px;max-width:480px;">
          <input type="text" style="padding:4px 8px;font-size:11.5px;" value="${escAttr(r.source_path || "")}" placeholder="Path file ${escAttr(effMode.toUpperCase())} (contoh: data\\data.xlsx)" oninput="multiJobRows[${i}].source_path=this.value">
          <button class="btn btn-sm" onclick="browseMultiJobData(${i})">Browse</button>
        </div>` : `<span style="font-size:11px;color:var(--muted);">Menjalankan [SETUP] &amp; [END] tanpa membaca file Excel/CSV/TXT.</span>`}
      </div>
    </div>`;
  }).join("");
  syncAllButtonStates();
}

async function launchMultiJobs(parallel = true) {
  const valid = multiJobRows.filter(r => r.config_path);
  if (!valid.length) { toast("Pilih minimal 1 config di Multi-Job Runner.", true); return; }
  const uniqMultiSessions = [...new Set(valid.map(r => String(r.session || "A").toUpperCase()))];
  for (const sName of uniqMultiSessions) {
    if (!checkProductionGate(sName)) return;
  }
  const jobs = valid.map(r => {
    const meta = getConfigMetaByPath(r.config_path);
    const effMode = r.mode_override === "default" ? (meta?.mode || "none") : r.mode_override;
    const ov = { session: r.session };
    if (String(r.session || "").toUpperCase() === "AUTO") ov.auto_launch = "yes";
    if (r.mode_override !== "default") {
      ov.mode = effMode;
    }
    if (effMode === "none") {
      ov.mode = "none"; ov.source_path = ""; ov.source_sheet = "";
      if (r.mode_override === "none" && (meta?.mode || "none") !== "none") {
        ov.output_path = ""; ov.output_sheet = ""; ov.generate_summary_sheet = "no";
      }
    } else if (r.source_path && r.source_path.trim()) {
      const nextSrc = r.source_path.trim();
      const origSrc = String(meta?.source_path || "").trim();
      ov.source_path = nextSrc;
      if (nextSrc !== origSrc) {
        ov.output_path = nextSrc;
      }
    }
    return {
      name: r.config_path.split(/[\\/]/).pop().replace(/\.txt$/i, ""),
      config_path: r.config_path,
      overrides: ov
    };
  });
  const res = await api("/api/runner/start", { jobs, parallel: !!parallel, stop_on_error: true });
  if (res.status !== "OK") {
    playBeep("error");
    if (res.errors && res.errors.length) showSafetyGateModal(res, "Multi-Job Gagal Pre-Flight Safety Gate");
    toast("GAGAL MULTI-JOB: " + (res.msg || "Cek detail."), true);
    return;
  }
  toast(`Menjalankan ${jobs.length} config (${parallel ? "Paralel Multi-Sesi" : "Berurutan"})...`);
  await switchTab("monitor", document.getElementById("tab-btn-monitor"));
  switchMonSubTab("live", document.getElementById("msub-btn-live"));
  pollRunnerStatus();
  refreshMonitorOverview();
}

function renderMonitorJobsFromList(jobsArr) {
  const listEl = document.getElementById("mon-jobs-list");
  if (!listEl) return;
  const activeCnt = jobsArr.filter(j => j.running).length;
  const monCnt = jobsArr.filter(j => j.running && j.monitor_state?.active).length;
  const totOk = jobsArr.reduce((acc, j) => acc + Number(j.success_count || 0), 0);
  const totFail = jobsArr.reduce((acc, j) => acc + Number(j.fail_count || 0), 0);
  document.getElementById("mon-kpi-active").textContent = String(activeCnt);
  document.getElementById("mon-kpi-mon").textContent = String(monCnt);
  document.getElementById("mon-kpi-ok").textContent = String(totOk);
  document.getElementById("mon-kpi-fail").textContent = String(totFail);

  if (!jobsArr.length) {
    listEl.innerHTML = '<div class="hint" style="padding:18px;text-align:center;">Belum ada job berjalan. Jalankan 1 atau banyak config dari tab <b>1. Run</b>.</div>';
    return;
  }

  listEl.innerHTML = jobsArr.map(j => {
    const stB = j.status_badge || (j.running ? "RUNNING" : "DONE");
    const bCls = stB === "MONITORING" ? "cyan" : (stB === "ERROR" ? "err" : ((stB === "PAUSED" || stB === "DEBUG_BP") ? "warn" : (stB === "DONE" ? "muted" : "")));
    const mon = j.monitor_state || {};
    const pct = j.total_rows > 0 ? Math.min(100, Math.round((j.current_row / j.total_rows) * 100)) : (j.running ? 100 : 0);
    const isSel = selectedMonJobId === j.job_id;

    // Live Step Progress strip (Opsi B: global combined SETUP + LOOP*Rows + END + Executed)
    const jGDone = Number(j.global_step_done || 0);
    const jGTot = Number(j.global_step_total || 0);
    const jGExec = Number(j.executed_steps || 0);
    const jGPct = jGTot > 0 ? Math.min(100, Math.round((jGDone / jGTot) * 100)) : (jGExec > 0 ? 100 : 0);
    let stepStrip = "";
    if (jGTot > 0 || j.step_total > 0 || j.step_label || jGExec > 0) {
      const secTag = j.step_section ? `[${escAttr(j.step_section)}]` : "";
      const stepNum = jGTot > 0
        ? `Step ${jGDone}/${jGTot} (${jGPct}%) · Exec: ${jGExec}`
        : (j.step_total > 0 ? `Step ${j.step_index}/${j.step_total}` : `Exec: ${jGExec}`);
      stepStrip = `<div class="step-prog-strip">
        <span><b>${secTag} ${stepNum}</b></span>
        <span class="st-lbl">${escAttr(j.step_label || "")}</span>
      </div>`;
    }

    let bodyHtml = stepStrip;
    if (mon.active) {
      const phaseTxt = mon.phase === "waiting" ? `Waiting next check (${mon.countdown_sec || 0}s)` : "Executing actions";
      bodyHtml += `<div class="mon-telemetry">
        <div><b>WHILE MONITORING</b> | Cycle: <b>#${mon.iteration || 0}</b> | Interval: <b>${escAttr(mon.interval_label || "10s")}</b> | Max Wait: <b>${escAttr(mon.max_wait_label || "1h")}</b></div>
        <div style="margin-top:3px;">Phase: <b style="color:#fde68a;">${escAttr(phaseTxt)}</b> | Elapsed: <b>${fmtDurSec(mon.elapsed_sec || j.elapsed_sec)}</b></div>
        <div style="margin-top:3px;color:#94a3b8;">Cond: ${escAttr(mon.cond || "-")} ${mon.line24 ? `| Line 24: ${escAttr(mon.line24)}` : ""}</div>
      </div>`;
    }
    bodyHtml += `<div style="margin-top:6px;">
      <div class="row" style="justify-content:space-between;font-size:11.5px;color:var(--muted);">
        <span>Data: <b style="color:#fff;">${j.current_row}/${j.total_rows}</b> | OK: <b style="color:var(--accent)">${j.success_count}</b> | Fail: <b style="color:var(--red)">${j.fail_count}</b> | Skip: <b style="color:var(--amber)">${j.skip_count}</b> | Steps: <b style="color:var(--cyan)">${jGExec}</b></span>
        <span>Duration: <b>${fmtDurSec(j.elapsed_sec)}</b> ${j.speed_rpm ? `(${j.speed_rpm}/m)` : ""}</span>
      </div>
      ${j.total_rows > 0
        ? `<div class="progress-wrap mt-6" style="height:6px;"><div class="progress-bar" style="width:${pct}%;"></div></div>`
        : (jGTot > 0 ? `<div class="progress-wrap mt-6" style="height:6px;"><div class="progress-bar-step" style="width:${jGPct}%;"></div></div>` : "")}
      <div class="hint" style="font-family:Consolas,monospace;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${escAttr(j.last_log || "")}</div>
    </div>`;

    return `<div class="job-card st-${escAttr(stB)} ${isSel ? "is-selected" : ""}">
      <div class="row" style="justify-content:space-between;flex-wrap:wrap;gap:6px;">
        <div class="row" style="gap:6px;flex-wrap:wrap;">
          <b>${escAttr(j.name)}</b>
          <span class="badge muted">Session ${escAttr(j.session)}</span>
          <span class="badge ${bCls}">${escAttr(stB)}</span>
          <span style="font-size:11px;color:var(--muted);">${escAttr(j.started_at)}${j.finished_at ? " - " + escAttr(j.finished_at) : ""}</span>
        </div>
        <div class="row" style="gap:4px;">
          ${j.running ? `<button class="btn btn-sm ${j.paused ? "btn-primary" : "btn-amber"}" onclick="togglePauseRunner('${escJsStr(j.job_id)}', ${j.paused ? "false" : "true"})">${j.paused ? "&#9654; Resume" : "&#10074;&#10074; Pause"}</button>` : ""}
          ${j.running ? `<button class="btn btn-sm btn-danger" onclick="stopRunner('${escJsStr(j.job_id)}')">&#9632; Stop</button>` : ""}
          <button class="btn btn-sm btn-blue" onclick="selectMonJobLogs('${escJsStr(j.job_id)}', '${escJsStr(j.name)}')">Log</button>
          ${j.summary_text ? `<button class="btn btn-sm" onclick="copyLastSummaryText((lastMonJobsArr.find(x=>x.job_id==='${escJsStr(j.job_id)}')||{}).summary_text)" title="Salin teks ringkasan eksekusi job ini">Summary</button>` : ""}
          ${j.last_output_path ? `<button class="btn btn-sm" onclick="api('/api/open_path',{path:'${escJsStr(j.last_output_path)}'})">Excel</button>` : ""}
          ${j.last_audit_pack ? `<button class="btn btn-sm" onclick="api('/api/open_path',{path:'${escJsStr(j.last_audit_pack)}'})">Audit</button>` : ""}
          ${j.last_trace_file ? `<button class="btn btn-sm btn-blue" onclick="openScreenTraceModal('${escJsStr(j.last_trace_file)}')" title="Putar ulang Screen Activity Trace (${Number(j.last_trace_frames || 0)} frame)">Trace</button>` : ""}
        </div>
      </div>
      ${bodyHtml}
    </div>`;
  }).join("");

  if (selectedMonJobId) loadSelectedMonJobLogs();
}

async function refreshMonitorOverview() {
  const r = await api("/api/monitor/overview");
  if (r.status !== "OK") return;
  schedulesCache = r.schedules || [];
  document.getElementById("mon-kpi-sch").textContent = String(r.schedule_active_count || 0);
  lastMonJobsArr = r.jobs || [];
  renderMonitorJobsFromList(lastMonJobsArr);
  renderSchedulesTable();
  syncAllButtonStates();
}

async function clearFinishedJobs() {
  const r = await api("/api/monitor/clear_finished", {});
  toast(`${r.removed || 0} job selesai dibersihkan dari papan monitoring.`);
  refreshMonitorOverview();
}

async function selectMonJobLogs(jobId, name) {
  selectedMonJobId = jobId;
  document.getElementById("mon-log-title").textContent = name || jobId;
  await loadSelectedMonJobLogs();
}

async function loadSelectedMonJobLogs() {
  if (!selectedMonJobId) return;
  const r = await api("/api/monitor/job_logs", { job_id: selectedMonJobId });
  if (r.status === "OK") {
    monJobLogsCache = r.logs || [];
    renderSelectedMonJobLogs();
  }
}

function setMonLogFilter(mode, btn) {
  activeMonLogFilter = mode;
  ["mflt-all", "mflt-mon", "mflt-err"].forEach(id => document.getElementById(id)?.classList.remove("active"));
  if (btn) btn.classList.add("active");
  renderSelectedMonJobLogs();
}

function renderSelectedMonJobLogs() {
  const box = document.getElementById("mon-log-box");
  if (!box) return;
  const q = (document.getElementById("mon-log-search")?.value || "").trim().toLowerCase();
  const lines = monJobLogsCache.filter(l => {
    const lo = l.toLowerCase();
    if (activeMonLogFilter === "mon" && !lo.includes("[monitor")) return false;
    if (activeMonLogFilter === "err" && !(lo.includes("[fatal") || lo.includes("[error") || lo.includes("[warn") || lo.includes("[gagal"))) return false;
    if (q && !lo.includes(q)) return false;
    return true;
  });
  box.innerHTML = lines.map(l => {
    const safe = l.replace(/&/g, "&amp;").replace(/</g, "&lt;");
    if (safe.includes("[FATAL") || safe.includes("[ERROR") || safe.includes("[GAGAL")) return `<div class="log-err">${safe}</div>`;
    if (safe.includes("[WARN") || safe.includes("[PAUSE") || safe.includes("[BREAKPOINT]")) return `<div class="log-warn">${safe}</div>`;
    if (safe.includes("[MONITOR]")) return `<div class="log-info">${safe}</div>`;
    if (safe.includes("BERHASIL") || safe.includes("SELESAI:")) return `<div class="log-ok">${safe}</div>`;
    return `<div>${safe}</div>`;
  }).join("") || '<div style="color:var(--muted);">Belum ada baris log yang cocok.</div>';
  box.scrollTop = box.scrollHeight;
}

/* ==================== MULTI-SCHEDULER UI ==================== */
async function loadSchedulesUI() {
  const r = await api("/api/schedules/list");
  schedulesCache = r.items || [];
  const actSch = schedulesCache.filter(x => x.enabled).length;
  const kpi = document.getElementById("mon-kpi-sch");
  if (kpi) kpi.textContent = String(actSch);
  renderSchedulesTable();
}

function fmtScheduleWhen(s) {
  const t = s.schedule_type || "daily";
  if (t === "interval") return `Every ${s.interval_min || 30}m`;
  if (t === "weekdays") return `Weekdays ${s.time_hm || "08:00"}`;
  if (t === "once") return `Once ${s.once_dt || "-"}`;
  return `Daily ${s.time_hm || "08:00"}`;
}

function renderSchedulesTable() {
  const tb = document.getElementById("sch-tbody");
  if (!tb) return;
  if (!schedulesCache.length) {
    tb.innerHTML = '<tr><td colspan="4" style="text-align:center;color:var(--muted);padding:16px;">Belum ada jadwal tersimpan. Klik <b>+ Buat Jadwal Baru</b>.</td></tr>';
    return;
  }
  tb.innerHTML = schedulesCache.map((s, idx) => {
    const cfgs = (s.entries || []).map(e => `${e.config_path.split(/[\\/]/).pop().replace(/\.txt$/i, "")}(${e.session})`).join(", ");
    return `<tr>
      <td style="padding:7px 6px;border-bottom:1px solid var(--border-soft);">
        <b>${escAttr(s.name)}</b> <span class="badge ${s.enabled ? "" : "muted"}" style="font-size:9.5px;">${s.enabled ? "ON" : "OFF"}</span>
        <div style="font-size:10.5px;color:#7dd3fc;margin-top:2px;">${(s.entries || []).length} config (${s.exec_mode === "parallel" ? "Paralel" : "Urut"}): ${escAttr(cfgs)}</div>
      </td>
      <td style="padding:7px 6px;border-bottom:1px solid var(--border-soft);">
        <div>${escAttr(fmtScheduleWhen(s))}</div>
        <div style="font-size:10.5px;color:var(--muted);">Next: ${escAttr(s.next_run || "-")}</div>
      </td>
      <td style="padding:7px 6px;border-bottom:1px solid var(--border-soft);font-size:10.5px;color:var(--muted);">
        <div>${escAttr(s.last_status || "-")}</div>
        <div>${escAttr(s.last_run || "")}</div>
      </td>
      <td style="padding:7px 6px;border-bottom:1px solid var(--border-soft);">
        <div class="row" style="gap:4px;flex-wrap:wrap;">
          <button class="btn btn-sm btn-primary" onclick="runScheduleNow('${escJsStr(s.id)}')" title="Jalankan sekarang">&#9654;</button>
          <button class="btn btn-sm" onclick="toggleScheduleEnable('${escJsStr(s.id)}', ${s.enabled ? "false" : "true"})">${s.enabled ? "Off" : "On"}</button>
          <button class="btn btn-sm btn-blue" onclick="openScheduleModal(${idx})">Edit</button>
          <button class="btn btn-sm btn-danger" onclick="deleteScheduleItem('${escJsStr(s.id)}')">&#10005;</button>
        </div>
      </td>
    </tr>`;
  }).join("");
}

function ensureScheduleTimeDropdowns() {
  const fillNum = (id, maxN, suffix = "") => {
    const el = document.getElementById(id);
    if (!el || el.options.length > 0) return;
    let html = "";
    for (let i = 0; i < maxN; i++) {
      const v = String(i).padStart(2, "0");
      html += `<option value="${v}">${v}${suffix}</option>`;
    }
    el.innerHTML = html;
  };
  fillNum("sch-hour", 24, " hr");
  fillNum("sch-min", 60, " min");
  fillNum("sch-once-hour", 24, " hr");
  fillNum("sch-once-min", 60, " min");
}

function setSchHM(hh, mm) {
  ensureScheduleTimeDropdowns();
  document.getElementById("sch-hour").value = String(hh).padStart(2, "0");
  document.getElementById("sch-min").value = String(mm).padStart(2, "0");
}

function _applyDateObjToOncePicker(dt) {
  ensureScheduleTimeDropdowns();
  const y = dt.getFullYear();
  const m = String(dt.getMonth() + 1).padStart(2, "0");
  const d = String(dt.getDate()).padStart(2, "0");
  const hh = String(dt.getHours()).padStart(2, "0");
  const mm = String(dt.getMinutes()).padStart(2, "0");
  document.getElementById("sch-once-date").value = `${y}-${m}-${d}`;
  document.getElementById("sch-once-hour").value = hh;
  document.getElementById("sch-once-min").value = mm;
}

function setSchOnceOffsetMin(offsetMin) {
  const dt = new Date(Date.now() + Number(offsetMin || 5) * 60000);
  _applyDateObjToOncePicker(dt);
}

function setSchOnceTomorrow(hh, mm) {
  const dt = new Date();
  dt.setDate(dt.getDate() + 1);
  dt.setHours(parseInt(hh, 10) || 8, parseInt(mm, 10) || 0, 0, 0);
  _applyDateObjToOncePicker(dt);
}

function toggleSchTypeInputs() {
  const t = document.getElementById("sch-type").value;
  document.getElementById("sch-time-wrap").style.display = (t === "daily" || t === "weekdays") ? "block" : "none";
  document.getElementById("sch-int-wrap").style.display = (t === "interval") ? "block" : "none";
  document.getElementById("sch-once-wrap").style.display = (t === "once") ? "block" : "none";
}

function openScheduleModal(idx) {
  ensureScheduleTimeDropdowns();
  const item = (idx !== null && idx !== undefined) ? schedulesCache[idx] : null;
  document.getElementById("sch-modal-title").textContent = item ? `Edit Jadwal: ${item.name}` : "Buat Jadwal Multi-Config Baru";
  document.getElementById("sch-edit-id").value = item?.id || "";
  document.getElementById("sch-name").value = item?.name || "";
  document.getElementById("sch-type").value = item?.schedule_type || "daily";

  const [dH, dM] = String(item?.time_hm || "08:00").split(":");
  setSchHM(dH || "08", dM || "00");
  document.getElementById("sch-int-min").value = String(item?.interval_min || 30);

  if (item?.once_dt && /^\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}/.test(item.once_dt)) {
    const clean = item.once_dt.replace("T", " ").trim();
    const [dPart, tPart] = clean.split(" ");
    const [oH, oM] = (tPart || "08:00").split(":");
    document.getElementById("sch-once-date").value = dPart;
    document.getElementById("sch-once-hour").value = String(oH || "08").padStart(2, "0");
    document.getElementById("sch-once-min").value = String(oM || "00").padStart(2, "0");
  } else {
    setSchOnceOffsetMin(10);
  }

  document.getElementById("sch-exec-mode").value = item?.exec_mode || "sequential";
  document.getElementById("sch-enabled").checked = item ? !!item.enabled : true;
  schModalEntries = item?.entries?.length
    ? JSON.parse(JSON.stringify(item.entries))
    : [{ config_path: configFilesList[0]?.path || "", session: "A" }];
  toggleSchTypeInputs();
  renderScheduleEntryRows();
  openModal("schedule-modal");
}

function addScheduleEntryRow() {
  const used = new Set(schModalEntries.map(e => e.session));
  const nextSess = ["A", "B", "C", "D", "E", "F"].find(s => !used.has(s)) || "A";
  schModalEntries.push({ config_path: configFilesList[0]?.path || "", session: nextSess });
  renderScheduleEntryRows();
}

function renderScheduleEntryRows() {
  const wrap = document.getElementById("sch-entries-wrap");
  if (!wrap) return;
  const cfgOpts = (cur) => configFilesList.length
    ? configFilesList.map(c => `<option value="${escAttr(c.path)}" ${c.path === cur ? "selected" : ""}>${escAttr(c.label)}</option>`).join("")
    : '<option value="">(configs\\ is empty)</option>';
  const sessOpts = (cur) => `<option value="AUTO" ${cur === "AUTO" ? "selected" : ""}>AUTO (.ws)</option>` +
    ["A", "B", "C", "D", "E", "F", "G", "H"].map(s => `<option value="${s}" ${s === cur ? "selected" : ""}>Session ${s}</option>`).join("");
  wrap.innerHTML = schModalEntries.map((e, i) => `<div class="cond-row">
    <b style="color:var(--muted);min-width:18px;">${i + 1}.</b>
    <select style="flex:1;" onchange="schModalEntries[${i}].config_path=this.value">${cfgOpts(e.config_path)}</select>
    <select style="width:118px;" onchange="schModalEntries[${i}].session=this.value" title="Sesi PC5250 target atau AUTO (.ws) untuk buka emulator baru otomatis">${sessOpts(e.session)}</select>
    <button class="btn btn-sm btn-danger" onclick="schModalEntries.splice(${i},1);renderScheduleEntryRows()">&#10005;</button>
  </div>`).join("");
}

async function submitSaveSchedule() {
  const stype = document.getElementById("sch-type").value;
  const hh = document.getElementById("sch-hour").value || "08";
  const mm = document.getElementById("sch-min").value || "00";
  const onceDate = document.getElementById("sch-once-date").value;
  const onceH = document.getElementById("sch-once-hour").value || "08";
  const onceM = document.getElementById("sch-once-min").value || "00";
  if (stype === "once" && !onceDate) {
    toast("Pilih tanggal di kalender terlebih dahulu.", true);
    return;
  }
  const payload = {
    id: document.getElementById("sch-edit-id").value,
    name: document.getElementById("sch-name").value.trim(),
    schedule_type: stype,
    time_hm: `${hh}:${mm}`,
    interval_min: parseInt(document.getElementById("sch-int-min").value || "30", 10),
    once_dt: onceDate ? `${onceDate} ${onceH}:${onceM}` : "",
    exec_mode: document.getElementById("sch-exec-mode").value,
    enabled: document.getElementById("sch-enabled").checked,
    entries: schModalEntries.filter(e => e.config_path)
  };
  const r = await api("/api/schedules/save", payload);
  if (r.status === "OK") {
    closeModal("schedule-modal");
    toast(`Jadwal '${payload.name}' tersimpan.`);
    await loadSchedulesUI();
  } else {
    toast("GAGAL SIMPAN JADWAL: " + (r.msg || ""), true);
  }
}

async function toggleScheduleEnable(id, enabled) {
  const r = await api("/api/schedules/toggle", { id, enabled });
  if (r.status === "OK") { toast(enabled ? "Jadwal diaktifkan." : "Jadwal dinonaktifkan."); await loadSchedulesUI(); }
  else toast(r.msg, true);
}

async function deleteScheduleItem(id) {
  if (!confirm("Hapus jadwal ini?")) return;
  const r = await api("/api/schedules/delete", { id });
  if (r.status === "OK") { toast("Jadwal dihapus."); await loadSchedulesUI(); }
  else toast(r.msg, true);
}

async function runScheduleNow(id) {
  const r = await api("/api/schedules/run_now", { id });
  if (r.status === "OK") {
    toast("Schedule triggered!");
    await switchTab("monitor", document.getElementById("tab-btn-monitor"));
    switchMonSubTab("live", document.getElementById("msub-btn-live"));
    pollRunnerStatus();
    refreshMonitorOverview();
  } else {
    playBeep("error");
    if (r.errors && r.errors.length) showSafetyGateModal(r, "Jadwal Gagal Safety Gate");
    toast("GAGAL JADWAL: " + (r.msg || ""), true);
    loadSchedulesUI();
  }
}

/* ==================== AUTH VAULT (WRITE-ONLY DPAPI) ==================== */
let authRows = [], activeVerifyTarget = null, activeChangeTarget = null;
async function refreshAuthAliases(showToast = false) {
  const p = cfgObj?.headers?.auth_path || document.getElementById("auth-file-path")?.value || "spv\\auth.enc";
  const r = await api("/api/auth/load", { path: p });
  if (r.status === "OK") {
    authAliasList = (r.profiles || []).map(x => x.alias);
    if (activeMainTab === "designer") renderEditor();
    if (showToast) toast(`Memuat ${authAliasList.length} profil dari ${p}.`);
  }
}
function updateAuthEncBadge(t) {
  const b = document.getElementById("auth-enc-badge");
  if (t === "DPAPI_V1") { b.className = "badge"; b.textContent = "Enkripsi: Windows DPAPI (Terkunci PC Ini)"; }
  else if (t === "LEGACY_B64") { b.className = "badge warn"; b.textContent = "Format Lama — Klik Simpan untuk Upgrade DPAPI"; }
  else { b.className = "badge warn"; b.textContent = "Brankas Baru"; }
}
async function browseAuthFile() { const r = await api("/api/browse", { type: "auth", mode: "save", title: "Pilih auth.enc", default_name: "auth.enc" }); if (r.path) { document.getElementById("auth-file-path").value = r.path; loadAuthVault(); } }
async function loadAuthVault() {
  const r = await api("/api/auth/load", { path: document.getElementById("auth-file-path").value.trim() });
  if (r.status !== "OK") { toast(r.msg, true); return; }
  authRows = r.profiles || []; authAliasList = authRows.map(x => x.alias);
  authDirty = false;
  updateAuthEncBadge(r.encryption || "NONE"); renderAuthTable(); syncAllButtonStates();
}
function renderAuthTable() {
  const tb = document.getElementById("auth-tbody");
  if (!authRows.length) { tb.innerHTML = '<tr><td colspan="4" style="text-align:center;color:var(--muted);padding:20px;">Belum ada profil. Klik <b>+ Tambah Profil</b>.</td></tr>'; return; }
  tb.innerHTML = authRows.map((p, i) => `<tr>
    <td style="padding:7px 8px;border-bottom:1px solid var(--border-soft);"><input type="text" value="${escAttr(p.alias)}" oninput="authRows[${i}].alias=this.value;authDirty=true;syncAllButtonStates()"></td>
    <td style="padding:7px 8px;border-bottom:1px solid var(--border-soft);"><input type="text" value="${escAttr(p.user)}" oninput="authRows[${i}].user=this.value;authDirty=true;syncAllButtonStates()"></td>
    <td style="padding:7px 8px;border-bottom:1px solid var(--border-soft);">${p.has_password ? '<span class="badge">&#128274; Tersimpan (Terkunci)</span>' : '<span class="badge warn">Kosong</span>'}</td>
    <td style="padding:7px 8px;border-bottom:1px solid var(--border-soft);"><div class="row"><button class="btn btn-sm btn-blue" onclick="openVerifyModal(${i})">Verify</button><button class="btn btn-sm btn-amber" onclick="openChangePwdModal(${i})">Change</button><button class="btn btn-sm btn-danger" onclick="deleteAuthProfile(${i})">Delete</button></div></td>
  </tr>`).join("");
}
function openVerifyModal(i) {
  activeVerifyTarget = authRows[i]; document.getElementById("verify-info").innerHTML = `Profil: <b>${escAttr(activeVerifyTarget.orig_alias)}</b> | User: <b>${escAttr(activeVerifyTarget.user)}</b>`;
  document.getElementById("verify-pwd-input").value = ""; const el = document.getElementById("verify-result"); el.style.display = "none"; el.textContent = "";
  openModal("verify-modal"); setTimeout(() => document.getElementById("verify-pwd-input").focus(), 40);
}
function closeVerifyModal() { document.getElementById("verify-pwd-input").value = ""; closeModal("verify-modal"); activeVerifyTarget = null; }
async function submitVerifyPassword() {
  const inp = document.getElementById("verify-pwd-input"), cand = inp.value; if (!cand) return;
  const r = await api("/api/auth/verify", { path: document.getElementById("auth-file-path").value.trim(), alias: activeVerifyTarget.orig_alias, password: cand });
  inp.value = ""; const el = document.getElementById("verify-result"); el.style.display = "block";
  if (r.status !== "OK") { el.style.background = "rgba(239,68,68,.15)"; el.style.border = "1px solid var(--red)"; el.style.color = "#fca5a5"; el.textContent = "ERROR: " + r.msg; return; }
  el.style.background = r.valid ? "rgba(16,185,129,.15)" : "rgba(239,68,68,.15)";
  el.style.border = r.valid ? "1px solid var(--accent)" : "1px solid var(--red)";
  el.style.color = r.valid ? "#6ee7b7" : "#fca5a5";
  el.textContent = r.valid ? "VALID — Password cocok dengan data tersimpan." : "TIDAK COCOK — Password salah.";
}
function openChangePwdModal(i) {
  activeChangeTarget = authRows[i]; document.getElementById("changepwd-info").innerHTML = `Profil: <b>${escAttr(activeChangeTarget.orig_alias)}</b> | User: <b>${escAttr(activeChangeTarget.user)}</b>`;
  document.getElementById("cp-new-1").value = ""; document.getElementById("cp-new-2").value = "";
  openModal("changepwd-modal"); setTimeout(() => document.getElementById("cp-new-1").focus(), 40);
}
function closeChangePwdModal() { document.getElementById("cp-new-1").value = ""; document.getElementById("cp-new-2").value = ""; closeModal("changepwd-modal"); activeChangeTarget = null; }
async function submitChangePassword() {
  const p1 = document.getElementById("cp-new-1").value, p2 = document.getElementById("cp-new-2").value;
  if (!p1 || p1 !== p2) { toast("Password baru kosong atau konfirmasi tidak sama!", true); return; }
  const r = await api("/api/auth/set_profile", { path: document.getElementById("auth-file-path").value.trim(), mode: "change_pass", orig_alias: activeChangeTarget.orig_alias, password: p1, confirm_password: p2 });
  if (r.status === "OK") { closeChangePwdModal(); toast("Password diperbarui & terenkripsi DPAPI."); loadAuthVault(); } else toast(r.msg, true);
}
function openAddProfileModal() { ["ap-alias", "ap-user", "ap-pass-1", "ap-pass-2"].forEach(id => document.getElementById(id).value = ""); openModal("addprof-modal"); setTimeout(() => document.getElementById("ap-alias").focus(), 40); }
function closeAddProfileModal() { ["ap-pass-1", "ap-pass-2"].forEach(id => document.getElementById(id).value = ""); closeModal("addprof-modal"); }
async function submitAddProfile() {
  const alias = document.getElementById("ap-alias").value.trim(), user = document.getElementById("ap-user").value.trim(), p1 = document.getElementById("ap-pass-1").value, p2 = document.getElementById("ap-pass-2").value;
  if (!alias || !user || !p1 || p1 !== p2) { toast("Lengkapi semua kolom dan pastikan konfirmasi cocok!", true); return; }
  const r = await api("/api/auth/set_profile", { path: document.getElementById("auth-file-path").value.trim(), mode: "add", alias, user, password: p1, confirm_password: p2 });
  if (r.status === "OK") { closeAddProfileModal(); toast("Profil baru tersimpan (DPAPI)."); loadAuthVault(); } else toast(r.msg, true);
}
async function deleteAuthProfile(i) { if (!confirm(`Hapus profil '${authRows[i].alias}'?`)) return; authRows.splice(i, 1); await saveAuthMeta(); }
async function saveAuthMeta() {
  const r = await api("/api/auth/save_meta", { path: document.getElementById("auth-file-path").value.trim(), profiles: authRows });
  if (r.status === "OK") { toast(`Brankas tersimpan (${r.count} profil, DPAPI).`); loadAuthVault(); } else toast(r.msg, true);
}

/* ==================== RULES, HISTORY & MAINTENANCE ==================== */
async function loadRulesList() {
  const r = await api("/api/rules/list"), sel = document.getElementById("rules-select"), prev = sel.value;
  sel.innerHTML = (r.files || []).map(f => `<option value="${escAttr(f)}">${escAttr(f)}</option>`).join("");
  if (prev && (r.files || []).includes(prev)) sel.value = prev;
  if (r.files?.length) loadRuleFile(); else document.getElementById("rules-editor").value = "";
  syncAllButtonStates();
}
async function loadRuleFile() { const p = document.getElementById("rules-select").value; if (!p) return; const r = await api("/api/configs/read", { path: p }); if (r.status === "OK") document.getElementById("rules-editor").value = r.text; }
async function newRuleFile() {
  const nm = prompt("Nama file di folder rules\\ (misal: error_ksm.txt):"); if (!nm) return;
  const r = await api("/api/rules/save", { path: nm, text: "# Tabel / Aturan RPA AS/400\n" });
  if (r.status === "OK") { toast("File dibuat: " + r.path); await loadRulesList(); document.getElementById("rules-select").value = r.path; loadRuleFile(); } else toast(r.msg, true);
}
async function saveRuleFile() {
  const p = document.getElementById("rules-select").value; if (!p) { toast("Pilih atau buat file dulu.", true); return; }
  const r = await api("/api/rules/save", { path: p, text: document.getElementById("rules-editor").value });
  if (r.status === "OK") toast("File tersimpan: " + r.path); else toast(r.msg, true);
}
async function loadRunHistoryUI() {
  const r = await api("/api/history"), tb = document.getElementById("hist-tbody"), items = r.items || [];
  if (!items.length) { tb.innerHTML = '<tr><td colspan="7" style="text-align:center;color:var(--muted);padding:18px;">Belum ada riwayat eksekusi.</td></tr>'; return; }
  tb.innerHTML = items.map(it => `<tr>
    <td style="padding:7px 8px;border-bottom:1px solid var(--border-soft);">${escAttr(it.timestamp)}</td>
    <td style="padding:7px 8px;border-bottom:1px solid var(--border-soft);"><b>${escAttr(it.name)}</b></td>
    <td style="padding:7px 8px;border-bottom:1px solid var(--border-soft);">${escAttr(it.session)}</td>
    <td style="padding:7px 8px;border-bottom:1px solid var(--border-soft);">${escAttr((it.mode || "").toUpperCase())}</td>
    <td style="padding:7px 8px;border-bottom:1px solid var(--border-soft);"><span style="color:var(--accent)">${it.success}</span> / <span style="color:var(--red)">${it.failed}</span> / <span style="color:var(--amber)">${it.skipped}</span></td>
    <td style="padding:7px 8px;border-bottom:1px solid var(--border-soft);">${it.duration_sec}s</td>
    <td style="padding:7px 8px;border-bottom:1px solid var(--border-soft);"><div class="row">
      ${it.output_path ? `<button class="btn btn-sm" onclick="api('/api/open_path',{path:'${escJsStr(it.output_path)}'})">Excel</button>` : ""}
      ${it.audit_pack ? `<button class="btn btn-sm btn-blue" onclick="api('/api/open_path',{path:'${escJsStr(it.audit_pack)}'})">Audit</button>` : ""}
      ${it.trace_file ? `<button class="btn btn-sm" onclick="openScreenTraceModal('${escJsStr(it.trace_file)}')" title="Buka Screen Activity Trace Viewer">Trace</button>` : ""}
    </div></td>
  </tr>`).join("");
}
async function runCleanupOldFiles() {
  if (!confirm("Hapus file log gambar, dump, audit pack, dan backup Excel yang berumur lebih dari 30 hari?")) return;
  const r = await api("/api/maintenance/cleanup", { days: 30 });
  if (r.status === "OK") toast(`Pembersihan selesai: ${r.deleted} file dihapus (${r.freed_mb} MB dibebaskan).`);
}
async function shutdownApp() { if (!confirm("Tutup RPA AS/400 Studio?")) return; await api("/api/shutdown", {}); window.close(); }


/* ==================== OUTLOOK WEB (OWA) MULTI-EMAIL PROFILES ==================== */
async function refreshMailProfilesCache(showToast = false) {
  const r = await api("/api/mail/profiles");
  if (r.status === "OK") {
    mailProfilesCache = r.profiles || [];
    const b = document.getElementById("mail-edge-badge");
    if (b) {
      b.className = r.edge_ok ? "badge" : "badge err";
      b.textContent = r.edge_ok ? "Edge Browser: Ready" : "Edge Browser: Not Found";
    }
    if (activeMainTab === "designer") renderEditor();
    if (showToast) toast(`Memuat ${mailProfilesCache.length} profil Outlook Web (OWA).`);
  }
}

async function loadMailProfilesUI() {
  await refreshMailProfilesCache(false);
  renderMailProfilesTable();
}

function renderMailProfilesTable() {
  const tb = document.getElementById("mail-prof-tbody");
  if (!tb) return;
  if (!mailProfilesCache.length) {
    tb.innerHTML = '<tr><td colspan="4" style="text-align:center;color:var(--muted);padding:20px;">Belum ada profil email Outlook Web. Klik <b>+ Add Email Profile</b> untuk mendaftarkan 1 atau banyak akun pengirim.</td></tr>';
    return;
  }
  tb.innerHTML = mailProfilesCache.map((p, idx) => `<tr>
    <td style="padding:8px;border-bottom:1px solid var(--border-soft);">
      <b style="color:#fff;">${escAttr(p.alias)}</b>
      <div style="font-size:10.5px;color:var(--muted);">Max ${p.max_mb} MB &middot; Tmo ${p.timeout_sec}s</div>
    </td>
    <td style="padding:8px;border-bottom:1px solid var(--border-soft);">
      <div style="color:#93c5fd;font-family:Consolas,monospace;font-size:11.5px;word-break:break-all;">${escAttr(p.owa_url)}</div>
      <div style="font-size:10.5px;color:var(--muted);margin-top:2px;">
        ${p.default_cc ? `CC: ${escAttr(p.default_cc)} &middot; ` : ""}${p.default_bcc ? `BCC: ${escAttr(p.default_bcc)} &middot; ` : ""}Folder: <code>${escAttr(p.edge_dir)}</code>
      </div>
    </td>
    <td style="padding:8px;border-bottom:1px solid var(--border-soft);">
      ${p.has_session ? '<span class="badge">&#10004; Session Saved</span>' : '<span class="badge warn">Not Logged In</span>'}
    </td>
    <td style="padding:8px;border-bottom:1px solid var(--border-soft);">
      <div class="row" style="gap:4px;flex-wrap:wrap;">
        <button class="btn btn-sm btn-primary" onclick="loginOwaProfile('${escJsStr(p.alias)}')" title="Buka jendela Edge khusus profil ini untuk login + MFA sekali">Login OWA</button>
        <button class="btn btn-sm btn-blue" onclick="checkOwaProfile('${escJsStr(p.alias)}')" title="Cek otomatis apakah sesi login OWA aktif">Check</button>
        <button class="btn btn-sm btn-purple" onclick="openMailTestModal('${escJsStr(p.alias)}')" title="Uji coba buat draft atau kirim email">Test</button>
        <button class="btn btn-sm" onclick="openMailProfileModal(${idx})">Edit</button>
        <button class="btn btn-sm btn-danger" onclick="deleteOwaProfile('${escJsStr(p.alias)}')">&#10005;</button>
      </div>
    </td>
  </tr>`).join("");
}

function openMailProfileModal(idx) {
  const item = (idx !== null && idx !== undefined) ? mailProfilesCache[idx] : null;
  document.getElementById("mp-modal-title").textContent = item ? `Edit Email Profile: ${item.alias}` : "Add Outlook Web (OWA) Profile";
  document.getElementById("mp-orig-alias").value = item?.alias || "";
  document.getElementById("mp-alias").value = item?.alias || "";
  document.getElementById("mp-url").value = item?.owa_url || "https://outlook.cloud.microsoft/mail/";
  document.getElementById("mp-cc").value = item?.default_cc || "";
  document.getElementById("mp-bcc").value = item?.default_bcc || "";
  document.getElementById("mp-max-mb").value = String(item?.max_mb || 10);
  document.getElementById("mp-timeout").value = String(item?.timeout_sec || 45);
  document.getElementById("mp-sig").value = item?.signature || "";
  openModal("mail-prof-modal");
  setTimeout(() => document.getElementById("mp-alias").focus(), 40);
}

async function submitSaveMailProfile() {
  const payload = {
    orig_alias: document.getElementById("mp-orig-alias").value.trim(),
    alias: document.getElementById("mp-alias").value.trim(),
    owa_url: document.getElementById("mp-url").value.trim(),
    default_cc: document.getElementById("mp-cc").value.trim(),
    default_bcc: document.getElementById("mp-bcc").value.trim(),
    max_mb: parseInt(document.getElementById("mp-max-mb").value || "10", 10),
    timeout_sec: parseInt(document.getElementById("mp-timeout").value || "45", 10),
    signature: document.getElementById("mp-sig").value
  };
  const r = await api("/api/mail/profiles/save", payload);
  if (r.status === "OK") {
    closeModal("mail-prof-modal");
    mailProfilesCache = r.profiles || [];
    renderMailProfilesTable();
    toast(`Profil email '${r.alias}' tersimpan.`);
  } else {
    toast("GAGAL: " + (r.msg || ""), true);
  }
}

async function loginOwaProfile(alias) {
  const r = await api("/api/mail/login", { alias });
  if (r.status === "OK") toast(r.msg);
  else toast("GAGAL: " + (r.msg || ""), true);
}

async function checkOwaProfile(alias) {
  toast(`Memeriksa sesi Outlook Web untuk '${alias}' (mohon tunggu)...`);
  const r = await api("/api/mail/check", { alias });
  if (r.status === "OK") {
    toast(r.msg, !r.logged_in);
    await loadMailProfilesUI();
  } else {
    toast("ERROR CEK OWA: " + (r.msg || ""), true);
  }
}

async function deleteOwaProfile(alias) {
  if (!confirm(`Hapus profil email '${alias}'?`)) return;
  const wipe = confirm(`Hapus juga folder sesi login Edge (cookies) untuk '${alias}'?`);
  const r = await api("/api/mail/profiles/delete", { alias, wipe_session: wipe });
  if (r.status === "OK") {
    mailProfilesCache = r.profiles || [];
    renderMailProfilesTable();
    toast(`Profil '${alias}' dihapus.`);
  } else {
    toast("GAGAL: " + (r.msg || ""), true);
  }
}

function openMailTestModal(alias) {
  document.getElementById("mt-alias").value = alias;
  document.getElementById("mt-alias-lbl").textContent = alias;
  const resEl = document.getElementById("mt-result");
  resEl.style.display = "none"; resEl.textContent = "";
  openModal("mail-test-modal");
  setTimeout(() => document.getElementById("mt-to").focus(), 40);
}

async function submitMailTestSend() {
  const alias = document.getElementById("mt-alias").value;
  const to = document.getElementById("mt-to").value.trim();
  if (!to) { toast("Isi alamat email tujuan (To) terlebih dahulu.", true); return; }
  const btn = document.getElementById("btn-mt-run");
  const resEl = document.getElementById("mt-result");
  btn.disabled = true; btn.textContent = "Running OWA...";
  resEl.style.display = "block";
  resEl.style.background = "rgba(59,130,246,.15)";
  resEl.style.border = "1px solid var(--blue)";
  resEl.style.color = "#93c5fd";
  resEl.textContent = "Membuka Outlook Web di background & memproses email uji coba...";
  try {
    const r = await api("/api/mail/test_send", {
      alias,
      to,
      subject: document.getElementById("mt-subject").value,
      body: document.getElementById("mt-body").value,
      action: document.getElementById("mt-action").value
    });
    const ok = r.status === "OK" && r.ok;
    resEl.style.background = ok ? "rgba(16,185,129,.15)" : "rgba(239,68,68,.15)";
    resEl.style.border = ok ? "1px solid var(--accent)" : "1px solid var(--red)";
    resEl.style.color = ok ? "#6ee7b7" : "#fca5a5";
    resEl.textContent = r.msg || (ok ? "Sukses." : "Gagal.");
    if (ok) await loadMailProfilesUI();
  } finally {
    btn.disabled = false; btn.textContent = "Run Test";
  }
}

/* ==================== v17.0 THEME, CTRL+K PALETTE & LIVE STEP PREVIEW ==================== */
function applyThemeMode(theme) {
  const isLight = theme === "light";
  document.documentElement.setAttribute("data-theme", isLight ? "light" : "dark");
  const btn = document.getElementById("btn-theme-toggle");
  if (btn) btn.innerHTML = isLight ? "&#9790; Dark" : "&#9728; Light";
}
function initTheme() {
  let saved = "light";
  try { saved = localStorage.getItem("rpa_studio_theme_v19") || "light"; } catch {}
  applyThemeMode(saved);
}
function toggleTheme() {
  const cur = document.documentElement.getAttribute("data-theme") === "light" ? "light" : "dark";
  const nxt = cur === "light" ? "dark" : "light";
  applyThemeMode(nxt);
  try { localStorage.setItem("rpa_studio_theme_v19", nxt); } catch {}
}

let cmdkItemsCache = [];
let cmdkSelIdx = 0;
let cmdkActiveCat = "all";
const CMDK_CATS = [
  { id: "all", label: "All" },
  { id: "Settings", label: "Settings" },
  { id: "Action", label: "Actions" },
  { id: "Add Step", label: "Add Step" },
  { id: "Workflow", label: "Workflow Steps" },
  { id: "Module", label: "Modules" },
  { id: "Asset", label: "Assets & Trace" },
];

const CMDK_STEP_SYNONYMS = {
  fill: "isi form input ketik label multi slot",
  fill_row: "isi baris subfile scroll pagedown pageup auto mark before after",
  fill_at: "isi koordinat baris kolom",
  type: "ketik teks newline sql",
  type_at: "ketik koordinat",
  press: "tekan tombol enter f1 f3 f12 pagedown pageup reset newline",
  wait_text: "tunggu teks layar muncul timeout",
  wait_ready: "tunggu oia ready",
  sleep: "jeda tidur delay tunggu detik",
  read: "baca koordinat baris 24 line24 ambil teks",
  read_near: "baca dekat label",
  read_subfile: "baca tabel subfile eksport excel",
  save: "simpan kolom excel hasil",
  save_img: "simpan gambar screenshot ke excel",
  snap: "screenshot foto layar bukti gambar png",
  mark: "tandai merah kotak highlight bukti sebelum sesudah",
  dump: "simpan teks layar 24x80 txt",
  if: "jika kondisi percabangan cek exists",
  while: "ulang loop selama kondisi",
  call: "panggil subroutine subflow",
  send_email: "kirim email owa outlook lampiran summary",
  use_auth: "login password kredensial vault auth",
  cursor_at: "pindah kursor koordinat",
  cursor_text: "pindah kursor teks",
  lookup: "cari tabel referensi table",
  log: "catatan log aktivitas",
  popup: "notifikasi pesan dialog",
};

function jumpToDesignerSetting(matchLabel, openAdvanced = false, ensureEnableKey = "") {
  switchTab("designer", document.getElementById("tab-btn-designer"));
  if (designerWorkspaceMode === "debug") setDesignerWorkspaceMode("design");
  if (ensureEnableKey && cfgObj?.headers && cfgObj.headers[ensureEnableKey] !== "yes") {
    cfgObj.headers[ensureEnableKey] = "yes";
  }
  selectSection("header");
  setTimeout(() => {
    const area = document.getElementById("editor-area");
    if (!area) return;
    if (openAdvanced) {
      area.querySelectorAll("details.adv-accordion").forEach(d => { d.open = true; });
    }
    const needle = String(matchLabel || "").toLowerCase();
    const labels = Array.from(area.querySelectorAll("label"));
    const hitLbl = labels.find(l => (l.textContent || "").toLowerCase().includes(needle));
    const box = hitLbl ? (hitLbl.parentElement || hitLbl) : area.querySelector(".card");
    if (box) {
      try { box.scrollIntoView({ block: "center", behavior: "smooth" }); } catch (e) {}
      const ctrl = box.querySelector("input, select, textarea");
      if (ctrl) {
        ctrl.classList.remove("setting-jump-flash");
        void ctrl.offsetWidth;
        ctrl.classList.add("setting-jump-flash");
        try { ctrl.focus(); } catch (e) {}
        setTimeout(() => ctrl.classList.remove("setting-jump-flash"), 1400);
      }
    }
  }, 40);
}

function jumpToWorkflowStep(secId, enginePath, stepObj) {
  switchTab("designer", document.getElementById("tab-btn-designer"));
  if (designerWorkspaceMode === "debug") setDesignerWorkspaceMode("design");
  selectSection(secId);
  if (stepObj && stepObj._collapsed) {
    stepObj._collapsed = false;
    renderEditor();
  }
  setTimeout(() => {
    const area = document.getElementById("editor-area");
    const card = area ? area.querySelector(`.step-card[data-epath="${CSS.escape(enginePath)}"]`) : null;
    if (card) {
      try { card.scrollIntoView({ block: "center", behavior: "smooth" }); } catch (e) {}
      card.classList.remove("step-rec-flash");
      void card.offsetWidth;
      card.classList.add("step-rec-flash");
      setTimeout(() => card.classList.remove("step-rec-flash"), 1400);
    }
  }, 40);
}

const CMDK_CONTROL_SYNONYMS = {
  "run-sound": "alert suara bunyi audio beep mute bisu matikan notifikasi sound bell",
  "run-screen-trace": "trace jejak layar rekam 24x80 continuous debug screen_trace",
  "run-skip-done": "skip completed lewati selesai status gambar has_image resume",
  "run-auto-backup": "backup cadangan excel otomatis aman",
  "run-auto-launch": "auto launch buka otomatis emulator ws hod",
  "run-auto-close": "auto close tutup otomatis emulator selesai",
  "run-use-data": "data excel csv txt loop source file mode",
  "run-sess": "sesi session 5250 pcomm acs",
  "run-backend": "emulator backend pcomm acs auto detect",
  "run-cfg": "config workflow pilih file",
  "run-data-file": "source file excel csv txt sumber",
  "run-out-file": "output file excel hasil simpan",
  "run-rows-limit": "baris range start end limit",
  "chk-rec-autowait": "record auto wait tunggu layar otomatis rekam",
  "trace-hl-diff": "trace diff sorot perubahan layar",
  "trace-only-err": "trace error gagal filter",
  "chk-batch-stop-err": "batch multi job stop error berhenti",
};

function jumpToDomControl(elId) {
  const el = document.getElementById(elId);
  if (!el) return;
  // 1. Switch Main Tab
  const view = el.closest(".view");
  if (view && view.id) {
    const tabMap = {
      "view-run": ["run", "tab-btn-run"],
      "view-designer": ["designer", "tab-btn-designer"],
      "view-monitor": ["monitor", "tab-btn-monitor"],
      "view-assets": ["assets", "tab-btn-assets"]
    };
    const m = tabMap[view.id];
    if (m) switchTab(m[0], document.getElementById(m[1]));
  }
  // 2. Switch Sub-Tab if inside one
  const subPane = el.closest("[id^='rsub-'], [id^='msub-'], [id^='asub-']");
  if (subPane && subPane.id) {
    if (subPane.id.startsWith("rsub-") && typeof switchRunSubTab === "function") {
      const k = subPane.id.slice(5);
      switchRunSubTab(k, document.getElementById("rsub-btn-" + k));
    } else if (subPane.id.startsWith("msub-") && typeof switchMonSubTab === "function") {
      const k = subPane.id.slice(5);
      switchMonSubTab(k, document.getElementById("msub-btn-" + k));
    } else if (subPane.id.startsWith("asub-") && typeof switchAssetSubTab === "function") {
      const k = subPane.id.slice(5);
      switchAssetSubTab(k, document.getElementById("asub-btn-" + k));
    }
  }
  // 3. Open any closed parent <details> accordions
  let p = el.parentElement;
  while (p) {
    if (p.tagName === "DETAILS") p.open = true;
    p = p.parentElement;
  }
  setTimeout(() => {
    const targetBox = el.closest("label") || el;
    try { targetBox.scrollIntoView({ block: "center", behavior: "smooth" }); } catch (e) {}
    targetBox.classList.remove("setting-jump-flash");
    void targetBox.offsetWidth;
    targetBox.classList.add("setting-jump-flash");
    try { el.focus(); } catch (e) {}
    setTimeout(() => targetBox.classList.remove("setting-jump-flash"), 1500);
  }, 50);
}

function scanAllUiControlsForCmdK(existingIds) {
  const scanned = [];
  if (typeof document === "undefined" || !document.querySelectorAll) return scanned;
  const views = [
    { sel: "#view-run", loc: "Tab Run" },
    { sel: "#view-designer", loc: "Tab Designer" },
    { sel: "#view-monitor", loc: "Tab Monitor" },
    { sel: "#view-assets", loc: "Tab Assets" }
  ];
  const skipIds = new Set(["cmdk-input", "palette-search", "step-search-input", "mod-name-input", "snippet-search", "log-search-input", "wb-var-filter"]);
  for (const v of views) {
    const root = document.querySelector(v.sel);
    if (!root) continue;
    root.querySelectorAll("input[id], select[id]").forEach(el => {
      const id = el.id;
      if (!id || skipIds.has(id) || existingIds.has(id)) return;
      const typ = String(el.type || "").toLowerCase();
      if (typ === "hidden" || typ === "file" || typ === "password" || typ === "search") return;
      // Extract clean human label from wrapping <label>, sibling <label>, title, or placeholder
      let lblText = "";
      const wrapLbl = el.closest("label");
      if (wrapLbl) lblText = (wrapLbl.textContent || "").replace(/\s+/g, " ").trim();
      if (!lblText && el.parentElement) {
        const sibLbl = el.parentElement.querySelector("label");
        if (sibLbl) lblText = (sibLbl.textContent || "").replace(/\s+/g, " ").trim();
      }
      if (!lblText) lblText = el.getAttribute("placeholder") || el.getAttribute("title") || "";
      lblText = lblText.replace(/\s+/g, " ").trim();
      if (!lblText || lblText.length < 2) return;
      existingIds.add(id);

      const isChk = typ === "checkbox";
      const syn = CMDK_CONTROL_SYNONYMS[id] || "";
      const tip = el.getAttribute("title") || (wrapLbl ? wrapLbl.getAttribute("title") : "") || "";
      const descTxt = tip ? `${v.loc} · ${tip.slice(0, 95)}` : `${v.loc} · ${isChk ? "Tekan Enter untuk langsung ON/OFF, atau klik Open untuk buka lokasinya" : "Lompat & sorot pengaturan ini"}`;
      scanned.push({
        group: "Settings",
        domId: id,
        title: `${isChk ? "Toggle" : "Option"}: ${lblText}`,
        desc: descTxt,
        kw: `${id} ${lblText} ${v.loc} ${syn} ${tip} pengaturan setting opsi toggle`,
        kbd: v.loc.replace("Tab ", ""),
        isToggle: isChk,
        toggleState: isChk ? !!el.checked : false,
        keepOpenOnToggle: isChk,
        run: () => {
          if (isChk) {
            el.checked = !el.checked;
            try { el.dispatchEvent(new Event("change", { bubbles: true })); } catch (e) {}
            if (typeof el.onchange === "function") { try { el.onchange(); } catch (e) {} }
            toast(`${lblText}: ${el.checked ? "ON" : "OFF"}`);
          } else {
            jumpToDomControl(id);
          }
        },
        jump: () => jumpToDomControl(id)
      });
    });
  }
  return scanned;
}

function buildCmdKCatalog() {
  const isDarkNow = document.documentElement.getAttribute("data-theme") !== "light";
  const out = [
    // === ACTIONS & QUICK TOGGLES ===
    { group: "Action", title: "Start / Stop Smart Recorder", desc: "Clean Record Mode (F1-F24 penuh, Smart Subfile fill_row + Auto-Mark)", kw: "rekam record live 5250 subfile", kbd: "Record", run: () => { switchTab("designer", document.getElementById("tab-btn-designer")); toggleTermRecord(); } },
    { group: "Action", title: "Capture Live 5250 Screen", desc: "Baca layar 5250 & field aktif di Screen Picker", kw: "tangkap layar capture pcomm acs picker", kbd: "Picker", run: () => { switchTab("designer", document.getElementById("tab-btn-designer")); grabLiveScreen(); } },
    { group: "Action", title: "Save Workflow", desc: "Simpan workflow Designer aktif ke folder configs\\", kw: "simpan save config", kbd: "Ctrl+S", run: () => saveModuleToDisk() },
    { group: "Action", title: "Validate Workflow (Pre-Flight)", desc: "Cek sintaks AST, Excel lock, & kesiapan sesi 5250", kw: "validasi cek error preflight safety", kbd: "Check", run: () => runPreflightCheck() },
    { group: "Action", title: "Toggle Dark / Light Theme", desc: "Ganti tampilan Dark Slate / Light Office secara instan", kw: "tema gelap terang warna theme dark light", kbd: "Theme", isToggle: true, toggleState: isDarkNow, keepOpenOnToggle: true, run: () => { toggleTheme(); toast(`Theme: ${document.documentElement.getAttribute("data-theme") === "light" ? "Light" : "Dark"}`); } },
    { group: "Action", title: "Toggle Compact Step Cards", desc: "Tampilkan kartu langkah ringkas 1 baris / lengkap", kw: "ringkas compact kartu kecil padat", kbd: "View", isToggle: true, toggleState: !!compactStepCards, keepOpenOnToggle: true, run: () => { toggleCompactCards(); } },
    { group: "Action", title: "Toggle Hide Disabled (OFF) Steps", desc: "Sembunyikan atau tampilkan langkah nonaktif (OFF)", kw: "sembunyikan hide off disabled nonaktif", kbd: "Filter", isToggle: true, toggleState: !!hideDisabledSteps, keepOpenOnToggle: true, run: () => { toggleHideDisabledSteps(); } },
    { group: "Action", title: "Toggle Live Data Preview (Excel)", desc: "Buka/tutup tabel pratinjau 5 baris Excel di Designer", kw: "excel data preview pratinjau kolom", kbd: "Data", run: () => { switchTab("designer", document.getElementById("tab-btn-designer")); toggleLiveExcelStrip(); } },
    { group: "Action", title: "Open Visual Subfile Mapper", desc: "Blok baris & kolom subfile untuk buat perintah read_subfile:", kw: "subfile tabel baca kolom read_subfile", kbd: "Subfile", run: () => { switchTab("designer", document.getElementById("tab-btn-designer")); openSubfileMapperModal(); } },
    { group: "Action", title: "Open Version History & Rollback", desc: "Lihat riwayat simpan config & 1-klik restore versi lama", kw: "riwayat versi history rollback backup", kbd: "History", run: () => { switchTab("designer", document.getElementById("tab-btn-designer")); openConfigHistoryModal(); } },
    { group: "Action", title: "Generate Excel Template", desc: "Buat file Excel template bersih sesuai kolom yang dipakai workflow", kw: "buat template excel kolom header", kbd: "Excel", run: () => { switchTab("designer", document.getElementById("tab-btn-designer")); generateExcelTemplate(); } },
    { group: "Action", title: "Export Workflow Package (.zip)", desc: "Ekspor config + tabel referensi ke 1 file ZIP", kw: "ekspor export zip paket bagikan", kbd: "ZIP", run: () => { switchTab("designer", document.getElementById("tab-btn-designer")); exportPackageZip(); } },
    { group: "Action", title: "Import Workflow Package (.zip)", desc: "Impor paket config .zip ke RPA Studio", kw: "impor import zip paket", kbd: "ZIP", run: () => { switchTab("designer", document.getElementById("tab-btn-designer")); importPackageZip(); } },
    { group: "Action", title: "Switch Designer: Design Mode", desc: "Kembali ke kanvas edit kartu langkah visual", kw: "design editor kartu visual", kbd: "Design", run: () => { switchTab("designer", document.getElementById("tab-btn-designer")); setDesignerWorkspaceMode("design"); } },
    { group: "Action", title: "Switch Designer: Debug Workbench", desc: "Buka mode Debug multi-breakpoint (F5 / F10 / Watch Vars)", kw: "debug breakpoint step over f5 f10 watch variabel", kbd: "Debug", run: () => { switchTab("designer", document.getElementById("tab-btn-designer")); setDesignerWorkspaceMode("debug"); } },
    { group: "Action", title: "Switch Right Pane: Code Preview (DSL)", desc: "Lihat & edit teks DSL config secara langsung", kw: "kode code dsl teks preview manual", kbd: "Code", run: () => { switchTab("designer", document.getElementById("tab-btn-designer")); switchRightPane("preview", document.querySelector(".right-tab:nth-child(2)")); } },
    { group: "Action", title: "Switch Right Pane: Screen Picker 5250", desc: "Buka layar interaktif Screen Picker / Control 5250", kw: "screen picker layar 5250 terminal", kbd: "Picker", run: () => { switchTab("designer", document.getElementById("tab-btn-designer")); switchRightPane("picker", document.querySelector(".right-tab:nth-child(1)")); } },
    { group: "Action", title: "Open Snippet Library", desc: "Sisipkan atau kelola blok langkah siap pakai (Login, Reset Menu)", kw: "snippet template login reset menu", kbd: "Snippet", run: () => { switchTab("designer", document.getElementById("tab-btn-designer")); openSnippetModal(); } },
    { group: "Action", title: "Copy Last Execution Summary", desc: "Salin teks ringkasan eksekusi siap tempel ke body email", kw: "salin copy summary ringkasan email laporan", kbd: "Summary", run: () => copyLastSummaryText() },
    { group: "Action", title: "Go to Tab: 1. Run (Single Job)", desc: "Jalankan satu workflow RPA dengan/tanpa file data", kw: "run jalankan eksekusi single", kbd: "Tab 1", run: () => { switchTab("run", document.getElementById("tab-btn-run")); switchRunSubTab("single", document.getElementById("rsub-btn-single")); } },
    { group: "Action", title: "Go to Tab: 1. Run > Multi-Job Batch", desc: "Jalankan beberapa config paralel/berurutan sekaligus", kw: "multi job batch paralel antrean", kbd: "Run", run: () => { switchTab("run", document.getElementById("tab-btn-run")); switchRunSubTab("multijob", document.getElementById("rsub-btn-multijob")); } },
    { group: "Action", title: "Go to Tab: 1. Run > Scheduler", desc: "Atur jadwal eksekusi otomatis harian/mingguan/berkala", kw: "jadwal scheduler otomatis cron timer", kbd: "Run", run: () => { switchTab("run", document.getElementById("tab-btn-run")); switchRunSubTab("scheduler", document.getElementById("rsub-btn-scheduler")); } },
    { group: "Action", title: "Go to Tab: 2. Designer", desc: "Visual Workflow Designer & Screen Picker 5250", kw: "designer edit buat script", kbd: "Tab 2", run: () => switchTab("designer", document.getElementById("tab-btn-designer")) },
    { group: "Action", title: "Go to Tab: 3. Monitor > Live Jobs", desc: "Pantau job berjalan, progress baris/step, & log real-time", kw: "monitor live status log", kbd: "Tab 3", run: () => { switchTab("monitor", document.getElementById("tab-btn-monitor")); switchMonSubTab("live", document.getElementById("msub-btn-live")); } },
    { group: "Action", title: "Go to Tab: 3. Monitor > Run History & Screen Trace", desc: "Riwayat eksekusi, Audit Pack ZIP, & pemutar Screen Activity Trace", kw: "history riwayat trace jejak layar audit zip", kbd: "Trace", run: () => { switchTab("monitor", document.getElementById("tab-btn-monitor")); switchMonSubTab("history", document.getElementById("msub-btn-history")); } },
    { group: "Action", title: "Go to Tab: 4. Assets > Credentials Vault", desc: "Kelola brankas password terenkripsi auth.enc (DPAPI)", kw: "password akun login vault auth credentials", kbd: "Assets", run: () => { switchTab("assets", document.getElementById("tab-btn-assets")); switchAssetSubTab("credentials", document.getElementById("asub-btn-credentials")); } },
    { group: "Action", title: "Go to Tab: 4. Assets > Email Profiles (OWA)", desc: "Kelola profil Outlook Web (OWA) & sesi login Edge", kw: "email owa outlook profil kirim mail", kbd: "Email", run: () => { switchTab("assets", document.getElementById("tab-btn-assets")); switchAssetSubTab("email", document.getElementById("asub-btn-email")); } },
    { group: "Action", title: "Go to Tab: 4. Assets > Rules & Reference Files", desc: "Kelola file tabel referensi & aturan bisnis", kw: "rules aturan tabel referensi", kbd: "Assets", run: () => { switchTab("assets", document.getElementById("tab-btn-assets")); switchAssetSubTab("rules", document.getElementById("asub-btn-rules")); } },
    { group: "Action", title: "Jump to [SETUP]", desc: "Pindah ke blok [SETUP] (dijalankan sekali di awal)", kw: "section setup awal login", kbd: "Block", run: () => { switchTab("designer", document.getElementById("tab-btn-designer")); selectSection("setup"); } },
    { group: "Action", title: "Jump to [LOOP]", desc: "Pindah ke blok [LOOP] (berulang per baris data Excel/CSV)", kw: "section loop baris ulang", kbd: "Block", run: () => { switchTab("designer", document.getElementById("tab-btn-designer")); selectSection("loop"); } },
    { group: "Action", title: "Jump to [END]", desc: "Pindah ke blok [END] (dijalankan di akhir, mis. kirim email summary)", kw: "section end akhir tutup email", kbd: "Block", run: () => { switchTab("designer", document.getElementById("tab-btn-designer")); selectSection("end"); } },
    { group: "Action", title: "Jump to Reference Tables ([TABLE])", desc: "Kelola tabel lookup CSV/Excel/Fixed-Width", kw: "table tabel lookup referensi", kbd: "Block", run: () => { switchTab("designer", document.getElementById("tab-btn-designer")); selectSection("tables"); } },

    // === DESIGNER WORKFLOW SETTINGS (DIRECT FOCUS + AUTO-EXPAND ADVANCED ACCORDION) ===
    { group: "Settings", title: "Setting: Data Mode (Excel / CSV / TXT / None)", desc: "Pilih sumber data perulangan atau mode None (Output-Only)", kw: "pengaturan mode data excel csv txt none loop", kbd: "Designer", run: () => jumpToDesignerSetting("Data Mode", false) },
    { group: "Settings", title: "Setting: Emulator Backend (Auto / PCOMM / IBM ACS)", desc: "Pilih deteksi otomatis PCOMM COM atau IBM i ACS EHLLAPI", kw: "pengaturan emulator pcomm acs ehllapi backend", kbd: "Designer", run: () => jumpToDesignerSetting("Emulator", false) },
    { group: "Settings", title: "Setting: 5250 Session (A-H / AUTO)", desc: "Pilih huruf sesi emulator tujuan atau AUTO (.ws / .hod)", kw: "pengaturan sesi session 5250 auto", kbd: "Designer", run: () => jumpToDesignerSetting("5250 Session", false) },
    { group: "Settings", title: "Setting: Auto-Launch & Emulator Profile (.ws / .hod)", desc: "Luncurkan otomatis file profil PCOMM .ws atau IBM ACS .hod", kw: "pengaturan auto launch ws hod profil buka emulator", kbd: "Designer", run: () => jumpToDesignerSetting("Auto-Launch", false) },
    { group: "Settings", title: "Setting: Close Emulator on Finish (auto_close)", desc: "Tutup otomatis sesi 5250 setelah workflow selesai", kw: "pengaturan tutup close finish auto_close emulator", kbd: "Designer", run: () => jumpToDesignerSetting("Close on Finish", false) },
    { group: "Settings", title: "Setting: Credentials Vault Path (auth_path)", desc: "Lokasi file brankas kredensial terenkripsi auth.enc", kw: "pengaturan auth_path password vault kredensial", kbd: "Designer", run: () => jumpToDesignerSetting("Credentials Vault", false) },
    { group: "Settings", title: "Setting: Source File & Source Sheet", desc: "Path file Excel/CSV/TXT sumber dan nama sheet data", kw: "pengaturan source_path source_sheet file sumber excel", kbd: "Designer", run: () => jumpToDesignerSetting("Source File", false) },
    { group: "Settings", title: "Setting: Output File & Output Sheet", desc: "Path file Excel hasil & sheet tujuan (termasuk Output-Only)", kw: "pengaturan output_path output_sheet hasil excel simpan", kbd: "Designer", run: () => jumpToDesignerSetting("Output", false) },
    { group: "Settings", title: "Setting: Auto-Backup Excel", desc: "Buat salinan cadangan Excel otomatis sebelum menimpa hasil", kw: "pengaturan backup cadangan excel auto_backup_excel", kbd: "Designer", run: () => jumpToDesignerSetting("Auto-Backup Excel", false) },
    { group: "Settings", title: "Setting: Skip Completed Rows (Custom Skip / Has Image)", desc: "Atur kolom cek (mis. BEFORE, AFTER), kondisi Value / Not Empty / Has Image", kw: "pengaturan skip completed lewati selesai status gambar has_image skip_check_cols", kbd: "Designer", run: () => jumpToDesignerSetting("Skip Completed Rows", false) },
    { group: "Settings", title: "Setting: OIA Timeout (ms)", desc: "Batas waktu tunggu sistem AS/400 siap menerima input (default_timeout)", kw: "pengaturan timeout oia tunggu ms waktu", kbd: "Designer", run: () => jumpToDesignerSetting("OIA Timeout", false) },
    { group: "Settings", title: "Setting: Settle Delay (ms)", desc: "Jeda stabilisasi layar setelah tombol host ditekan (settle_ms)", kw: "pengaturan settle delay jeda kecepatan ms", kbd: "Designer", run: () => jumpToDesignerSetting("Settle Delay", false) },
    { group: "Settings", title: "Setting: Pause Hotkey (SHIFT+F9)", desc: "Tombol pintas jeda/lanjut saat RPA sedang berjalan", kw: "pengaturan pause hotkey tombol pintas jeda", kbd: "Designer", run: () => jumpToDesignerSetting("Pause Hotkey", false) },
    { group: "Settings", title: "Setting: Stop / Emergency Hotkey (SHIFT+ESC)", desc: "Tombol pintas berhenti darurat saat RPA berjalan", kw: "pengaturan stop emergency hotkey berhenti darurat", kbd: "Designer", run: () => jumpToDesignerSetting("Stop Hotkey", false) },
    { group: "Settings", title: "Setting: Screenshot Mode (5250 Color / Classic)", desc: "Pilih mode warna asli 5250 atau klasik hijau/merah untuk snap:", kw: "pengaturan screenshot capture_mode warna 5250 color classic bukti gambar", kbd: "Advanced", run: () => jumpToDesignerSetting("Screenshot Mode", true) },
    { group: "Settings", title: "Setting: Default Email Profile (OWA)", desc: "Pilih profil pengirim Outlook Web (OWA) bawaan workflow", kw: "pengaturan email owa mail_profile outlook kirim", kbd: "Advanced", run: () => jumpToDesignerSetting("Default Email", true) },
    { group: "Settings", title: "Setting: Screen Activity Trace (24x80 Continuous Log)", desc: "Aktifkan perekaman layar 24x80 terus-menerus di setiap aksi tombol/input", kw: "pengaturan screen_trace trace jejak layar terus menerus debug rekam layar", kbd: "Advanced", run: () => jumpToDesignerSetting("Screen Activity Trace", true) },
    { group: "Settings", title: "Setting: Output Folders (Log, Capture, Error, Dump, Audit Pack)", desc: "Atur folder penyimpanan log aktivitas, bukti PNG, dump TXT, & ZIP audit", kw: "pengaturan folder log_dir capture_log_dir error_log_dir dump_log_dir audit_pack_dir", kbd: "Advanced", run: () => jumpToDesignerSetting("Activity Log Folder", true) },
  ];

  // LIVE DOM AUTO-SCAN: seluruh checkbox, select, input lintas 4 tab (termasuk Alert Sound, Screen Trace, Skip Completed, Auto-Wait Record, dll. meski di tab/menu tertutup!)
  const seenDomIds = new Set();
  for (const sc of scanAllUiControlsForCmdK(seenDomIds)) {
    out.push(sc);
  }

  // Subflows ([SUB: ...])
  for (const subName of Object.keys(cfgObj?.subs || {})) {
    out.push({
      group: "Action",
      title: `Jump to [SUB: ${subName}]`,
      desc: `Buka subflow ${subName} (${countStepsRecursive(cfgObj.subs[subName])} langkah)`,
      kw: `sub subflow subroutine ${subName}`,
      kbd: "SUB",
      run: () => { switchTab("designer", document.getElementById("tab-btn-designer")); selectSection("sub:" + subName); }
    });
  }
  if ((cfgObj?.on_error || []).length > 0) {
    out.push({ group: "Action", title: "Jump to [ON_ERROR]", desc: "Legacy [ON_ERROR] block", kw: "on_error error handler", kbd: "Block", run: () => { switchTab("designer", document.getElementById("tab-btn-designer")); selectSection("on_error"); } });
  }

  // Active Workflow Steps (lintas semua blok SETUP / LOOP / END / ON_ERROR / SUB)
  if (cfgObj) {
    const sections = [
      { id: "setup", label: "[SETUP]", arr: cfgObj.setup || [] },
      { id: "loop", label: "[LOOP]", arr: cfgObj.loop || [] },
      { id: "end", label: "[END]", arr: cfgObj.end || [] },
      { id: "on_error", label: "[ON_ERROR]", arr: cfgObj.on_error || [] },
      ...Object.keys(cfgObj.subs || {}).map(sn => ({ id: "sub:" + sn, label: `[SUB: ${sn}]`, arr: cfgObj.subs[sn] || [] })),
    ];
    const walkSteps = (sec, list, prefix) => {
      (list || []).forEach((st, idx) => {
        if (!st) return;
        const epath = `${prefix}[${idx}]`;
        const um = getStepUnifiedMeta(st);
        const summary = `${um.badge} ${um.summary}`.trim();
        out.push({
          group: "Workflow",
          title: `${sec.label} #${idx + 1} · ${summary.slice(0, 72)}`,
          desc: `${st.disabled ? "[OFF] " : ""}${(um.pills || []).map(p => p.txt).join(" · ")}${um.pills?.length ? " · " : ""}Klik untuk lompat ke kartu ini`,
          kw: `${sec.label} ${st.type} ${um.badge} ${Object.values(st).filter(v => typeof v === "string" || typeof v === "number").join(" ")}`,
          kbd: sec.label,
          run: () => jumpToWorkflowStep(sec.id, epath, st)
        });
        if (Array.isArray(st.thenSteps)) walkSteps(sec, st.thenSteps, `${epath}.then`);
        if (Array.isArray(st.elseSteps)) walkSteps(sec, st.elseSteps, `${epath}.else`);
        if (Array.isArray(st.steps)) walkSteps(sec, st.steps, `${epath}.steps`);
      });
    };
    sections.forEach(sec => walkSteps(sec, sec.arr, sec.id));
  }

  // Saved Config Modules (.txt / .cfg)
  for (const cfgPath of (configFilesList || [])) {
    const nm = String(cfgPath || "").split(/[\\/]/).pop();
    out.push({
      group: "Module",
      title: `Open Module: ${nm}`,
      desc: `Muat ${cfgPath} ke Designer`,
      kw: `modul config file buka load ${cfgPath} ${nm}`,
      kbd: "Config",
      run: () => { switchTab("designer", document.getElementById("tab-btn-designer")); loadConfigIntoDesigner(cfgPath, false); }
    });
  }

  // Assets: Snippets, Auth Profiles, Mail OWA Profiles, Schedules, Monitor Jobs / Trace
  (snippetsCache || []).forEach((sn, idx) => {
    out.push({
      group: "Asset",
      title: `Insert Snippet: ${sn.name}`,
      desc: sn.desc || "Sisipkan snippet ke blok aktif di Designer",
      kw: `snippet template sisip ${sn.name} ${sn.desc || ""}`,
      kbd: "Snippet",
      run: () => { switchTab("designer", document.getElementById("tab-btn-designer")); ensureValidRecordTargetSection(); insertSnippetIntoDesigner(idx); }
    });
  });
  (authAliasList || []).forEach((alias) => {
    out.push({
      group: "Asset",
      title: `Auth Profile: ${alias}`,
      desc: "Buka brankas Credentials Vault di Tab Assets",
      kw: `auth login password vault kredensial ${alias}`,
      kbd: "Auth",
      run: () => { switchTab("assets", document.getElementById("tab-btn-assets")); switchAssetSubTab("credentials", document.getElementById("asub-btn-credentials")); }
    });
  });
  (mailProfilesCache || []).forEach((mp) => {
    out.push({
      group: "Asset",
      title: `Email OWA Profile: ${mp.alias}`,
      desc: `Status: ${mp.has_session ? "Session Ready" : "Need Login"} · Kelola di Assets > Email`,
      kw: `email owa outlook profil ${mp.alias}`,
      kbd: "OWA",
      run: () => { switchTab("assets", document.getElementById("tab-btn-assets")); switchAssetSubTab("email", document.getElementById("asub-btn-email")); }
    });
  });
  (schedulesCache || []).forEach((sc) => {
    out.push({
      group: "Asset",
      title: `Schedule: ${sc.name || sc.config_path || "Job"}`,
      desc: `${sc.enabled ? "Active" : "Paused"} · ${sc.time || ""} · Buka di Run > Scheduler`,
      kw: `jadwal schedule cron ${sc.name || ""} ${sc.config_path || ""}`,
      kbd: "Schedule",
      run: () => { switchTab("run", document.getElementById("tab-btn-run")); switchRunSubTab("scheduler", document.getElementById("rsub-btn-scheduler")); }
    });
  });
  (lastMonJobsArr || []).slice(0, 12).forEach((j) => {
    out.push({
      group: "Asset",
      title: `Job ${j.running ? "[RUNNING]" : "[DONE]"}: ${j.name || j.job_id}`,
      desc: `${j.status || ""} · ${j.screen_trace_file ? "Ada Screen Trace · " : ""}Buka di Monitor`,
      kw: `job monitor trace riwayat log ${j.name || ""} ${j.job_id || ""} ${j.status || ""}`,
      kbd: j.screen_trace_file ? "Trace" : "Monitor",
      run: () => {
        if (j.screen_trace_file && typeof openScreenTraceViewer === "function") {
          openScreenTraceViewer(j.screen_trace_file, j.name || j.job_id);
        } else {
          switchTab("monitor", document.getElementById("tab-btn-monitor"));
        }
      }
    });
  });

  // Add Step: 19 Unified Core Actions + Deep Mode Shortcuts
  const addStepDirect = (type, patch = null) => {
    switchTab("designer", document.getElementById("tab-btn-designer"));
    const target = ensureValidRecordTargetSection();
    if (!target) return;
    const def = CMD_DEFS.find(d => d.type === type);
    if (!def) return;
    pushUndoSnapshot();
    const st = JSON.parse(JSON.stringify({ type: def.type, ...(def.def || {}), ...(patch || {}) }));
    target.push(st);
    renderSubList();
    renderEditor();
    scrollRecordedStepIntoView(st, true);
    onAfterStepChange();
    const um = getStepUnifiedMeta(st);
    toast(`Added '${um.badge}' to ${activePickerTarget ? activePickerTarget.label : activeSection.toUpperCase()}.`);
  };
  for (const a of (UNIFIED_ACTIONS || [])) {
    out.push({
      group: "Add Step",
      title: `+ ${a.title} (${(a.modes || []).slice(0, 2).join(" / ")})`,
      desc: a.desc,
      kw: `${a.id} ${a.title} ${a.defaultType} ${(a.modes || []).join(" ")} ${a.kw || ""}`,
      kbd: CAT_BADGE_LABELS[a.cat] || a.cat,
      run: () => addStepDirect(a.defaultType)
    });
  }
  const deepModeShortcuts = [
    { title: "+ Input · Subfile Row (Auto-Scroll)", type: "fill_row", desc: "Cari baris subfile lintas halaman & isi kotak input + Auto-Mark", kw: "fill_row subfile scroll pagedown pageup", kbd: "INPUT" },
    { title: "+ Input · Coordinate (Row, Col)", type: "fill_at", desc: "Isi langsung pada koordinat (baris, kolom)", kw: "fill_at koordinat coord", kbd: "INPUT" },
    { title: "+ Wait · Text Disappears", type: "wait_text", patch: { mode: "disappear", text: "Processing..." }, desc: "Tunggu teks loading/proses hilang dari layar", kw: "wait_text disappear hilang loading", kbd: "READ" },
    { title: "+ Wait · Delay (Sleep)", type: "sleep", desc: "Jeda waktu statis beberapa detik", kw: "sleep delay jeda tidur", kbd: "READ" },
    { title: "+ Read Screen · Subfile Table", type: "read_subfile", desc: "Sapu semua halaman tabel subfile ke sheet Excel", kw: "read_subfile tabel subfile", kbd: "READ" },
    { title: "+ Dialog · Operator Text Input → [VAR]", type: "ask", patch: { input: "yes", var: "INPUT_OP", msg: "Masukkan nilai:" }, desc: "Kotak ketik bebas dari operator disimpan ke [VAR]", kw: "ask input dialog ketik operator", kbd: "LOGIC" },
    { title: "+ Flow · STOP Entire Process", type: "stop", desc: "Hentikan total seluruh proses RPA secara bersih", kw: "stop berhenti hentikan total", kbd: "LOGIC" }
  ];
  for (const dm of deepModeShortcuts) {
    out.push({ group: "Add Step", title: dm.title, desc: dm.desc, kw: dm.kw, kbd: dm.kbd, run: () => addStepDirect(dm.type, dm.patch || null) });
  }
  return out;
}

function setCmdKCategory(cat) {
  cmdkActiveCat = cat || "all";
  cmdkSelIdx = 0;
  renderCmdKList();
  document.getElementById("cmdk-input")?.focus();
}

function filterCmdKItems(allItems, rawQuery, activeCat) {
  let q = String(rawQuery || "").trim().toLowerCase();
  let forcedCat = activeCat || "all";
  if (q.startsWith("?")) { forcedCat = "Settings"; q = q.slice(1).trim(); }
  else if (q.startsWith("@")) { forcedCat = "Module"; q = q.slice(1).trim(); }
  else if (q.startsWith("#")) { forcedCat = "Workflow"; q = q.slice(1).trim(); }
  else if (q.startsWith("+")) { forcedCat = "Add Step"; q = q.slice(1).trim(); }
  else if (q.startsWith(">")) { forcedCat = "Action"; q = q.slice(1).trim(); }

  const pool = forcedCat === "all" ? allItems : allItems.filter(it => it.group === forcedCat);
  if (!q) return { items: pool.slice(0, 45), forcedCat, total: pool.length };

  const tokens = q.split(/\s+/).filter(Boolean);
  const scored = [];
  for (const it of pool) {
    const titleL = String(it.title || "").toLowerCase();
    const hay = `${titleL} ${String(it.desc || "").toLowerCase()} ${String(it.kw || "").toLowerCase()} ${String(it.group || "").toLowerCase()} ${String(it.kbd || "").toLowerCase()}`;
    let matched = 0;
    for (const tk of tokens) {
      if (hay.includes(tk)) matched++;
    }
    if (matched === tokens.length) {
      let score = 100;
      if (titleL.includes(q)) score += 40;
      if (titleL.startsWith(q)) score += 25;
      if (it.isToggle) score += 14;
      if (it.group === "Settings" || it.group === "Action") score += 10;
      scored.push({ it, score });
    }
  }
  scored.sort((a, b) => b.score - a.score);
  return { items: scored.slice(0, 55).map(x => x.it), forcedCat, total: scored.length };
}

function openCmdK() {
  const m = document.getElementById("cmdk-modal");
  const inp = document.getElementById("cmdk-input");
  if (!m || !inp) return;
  inp.value = "";
  cmdkActiveCat = "all";
  suppressBrowserAutofill(inp);
  cmdkSelIdx = 0;
  m.classList.add("cmdk-open");
  m.style.display = "flex";
  renderCmdKList();
  setTimeout(() => { suppressBrowserAutofill(inp); inp.focus(); }, 20);
}
function closeCmdK() {
  const m = document.getElementById("cmdk-modal");
  if (m) { m.style.display = "none"; m.classList.remove("cmdk-open"); }
}
function renderCmdKList() {
  const listEl = document.getElementById("cmdk-list");
  const catsEl = document.getElementById("cmdk-cats");
  const cntEl = document.getElementById("cmdk-count");
  const rawQ = document.getElementById("cmdk-input")?.value || "";
  if (!listEl) return;
  const all = buildCmdKCatalog();
  const res = filterCmdKItems(all, rawQ, cmdkActiveCat);
  cmdkItemsCache = res.items;
  if (cntEl) cntEl.textContent = `${res.total}`;
  if (catsEl) {
    catsEl.innerHTML = CMDK_CATS.map(c => {
      const cnt = c.id === "all" ? all.length : all.filter(it => it.group === c.id).length;
      const isAct = res.forcedCat === c.id;
      return `<button type="button" class="cmdk-cat-btn${isAct ? " active" : ""}" onclick="setCmdKCategory('${escJsStr(c.id)}')">${escAttr(c.label)} (${cnt})</button>`;
    }).join("");
  }
  if (cmdkSelIdx >= cmdkItemsCache.length) cmdkSelIdx = 0;
  if (!cmdkItemsCache.length) {
    listEl.innerHTML = '<div class="hint" style="padding:14px;text-align:center;">Tidak ada pengaturan, fitur, langkah, atau modul yang cocok. Coba kata kunci lain (mis. <b>alert</b>, <b>suara</b>, <b>skip</b>, <b>trace</b>, <b>email</b>, <b>subfile</b>).</div>';
    return;
  }
  let html = "";
  let lastGroup = "";
  cmdkItemsCache.forEach((it, i) => {
    if (it.group !== lastGroup) {
      lastGroup = it.group;
      html += `<div class="cmdk-group-hdr">${escAttr(lastGroup)}</div>`;
    }
    const rightHTML = it.isToggle
      ? `<div class="cmdk-right-wrap">
          <span class="cmdk-toggle-pill ${it.toggleState ? "is-on" : "is-off"}">${it.toggleState ? "ON" : "OFF"}</span>
          ${typeof it.jump === "function" ? `<button type="button" class="cmdk-go-btn" onclick="event.stopPropagation();jumpCmdKItem(${i})" title="Buka &amp; sorot lokasi pengaturan ini">Open</button>` : ""}
          <span class="cmdk-kbd">${escAttr(it.kbd)}</span>
        </div>`
      : `<span class="cmdk-kbd">${escAttr(it.kbd)}</span>`;
    html += `
      <div class="cmdk-item ${i === cmdkSelIdx ? "active" : ""}" data-cmdk-idx="${i}" onclick="execCmdKItem(${i})">
        <div style="min-width:0;">
          <div class="cmdk-item-title">${escAttr(it.title)}</div>
          <div class="cmdk-item-desc">${escAttr(it.desc)}</div>
        </div>
        ${rightHTML}
      </div>`;
  });
  listEl.innerHTML = html;
  const actEl = listEl.querySelector(`.cmdk-item[data-cmdk-idx="${cmdkSelIdx}"]`);
  if (actEl) { try { actEl.scrollIntoView({ block: "nearest" }); } catch (e) {} }
}
function jumpCmdKItem(i) {
  const it = cmdkItemsCache[i];
  closeCmdK();
  if (it && typeof it.jump === "function") it.jump();
}
function execCmdKItem(i) {
  const it = cmdkItemsCache[i];
  if (!it) { closeCmdK(); return; }
  if (it.keepOpenOnToggle) {
    if (typeof it.run === "function") it.run();
    renderCmdKList();
    return;
  }
  closeCmdK();
  if (typeof it.run === "function") it.run();
}
function onCmdKKeyDown(ev) {
  if (ev.key === "Escape") { ev.preventDefault(); closeCmdK(); return; }
  if (ev.key === "Tab") {
    ev.preventDefault();
    const idx = CMDK_CATS.findIndex(c => c.id === cmdkActiveCat);
    const nextIdx = (idx + (ev.shiftKey ? -1 : 1) + CMDK_CATS.length) % CMDK_CATS.length;
    setCmdKCategory(CMDK_CATS[nextIdx].id);
    return;
  }
  if (ev.key === "ArrowDown") { ev.preventDefault(); cmdkSelIdx = (cmdkSelIdx + 1) % Math.max(1, cmdkItemsCache.length); renderCmdKList(); return; }
  if (ev.key === "ArrowUp") { ev.preventDefault(); cmdkSelIdx = (cmdkSelIdx - 1 + Math.max(1, cmdkItemsCache.length)) % Math.max(1, cmdkItemsCache.length); renderCmdKList(); return; }
  if (ev.key === "Enter") { ev.preventDefault(); execCmdKItem(cmdkSelIdx); }
}
function initCmdKShortcut() {
  document.addEventListener("keydown", (ev) => {
    if ((ev.ctrlKey || ev.metaKey) && String(ev.key || "").toLowerCase() === "k") {
      ev.preventDefault();
      const m = document.getElementById("cmdk-modal");
      if (m && m.style.display === "flex") closeCmdK();
      else openCmdK();
    }
  });
}

function resolveStepTargetCells(step) {
  const cells = [];
  if (!step || !screenLines.length) return cells;
  const totalR = screenLines.length;
  const totalC = (screenLines[0] || "").length || 80;
  const addSpan = (r, c, ln) => {
    const rr = parseInt(r, 10), cc = parseInt(c, 10), ll = Math.max(1, parseInt(ln, 10) || 1);
    if (!Number.isFinite(rr) || !Number.isFinite(cc) || rr < 1 || rr > totalR || cc < 1 || cc > totalC) return;
    const c2 = Math.min(totalC, cc + ll - 1);
    for (let x = cc; x <= c2; x++) cells.push(`${rr},${x}`);
  };
  const findLbl = (lbl, rowsSpec, occSpec) => {
    const q = String(lbl || "").trim();
    if (!q || /^\[[A-Za-z0-9_]+\]$/.test(q)) return null;
    let r1 = 1, r2 = totalR;
    const rm = String(rowsSpec || "").trim().match(/^(\d+)(?:\s*-\s*(\d+))?$/);
    if (rm) { r1 = Math.max(1, Number(rm[1])); r2 = Math.min(totalR, Number(rm[2] || rm[1])); }
    const hits = [];
    for (let r = r1; r <= r2; r++) {
      for (const hm of findFlexMatchesInLine(screenLines[r - 1] || "", q, false)) {
        hits.push({ r, c: hm.c1, c2: hm.c2 });
      }
    }
    if (!hits.length) return null;
    const oc = String(occSpec || "1").trim().toLowerCase();
    if (oc === "last") return hits[hits.length - 1];
    const k = Math.max(1, parseInt(oc, 10) || 1) - 1;
    return hits[k] || null;
  };
  const t = step.type || "";
  if (t === "read") {
    addSpan(step.row, step.col, step.len || 10);
  } else if (t === "fill_at" || t === "type_at" || t === "cursor_at") {
    const fld = findFieldAt(parseInt(step.row, 10), parseInt(step.col, 10));
    addSpan(step.row, step.col, fld ? fld.len : 4);
  } else if (t === "fill" || t === "read_near" || t === "focus") {
    const pos = findLbl(step.label, step.rows, step.occurrence);
    if (pos) {
      if (t === "fill" && Array.isArray(step.slots) && step.slots.length) {
        step.slots.forEach(sl => {
          if (sl.disabled) return;
          const d = String(sl.dir || "right").toLowerCase();
          const cands = computeLocalCandidatesForSelection(pos, d);
          const hit = cands.find(c => c.dir === d && String(c.slot) === String(sl.slot || 1));
          if (hit) addSpan(hit.row, hit.col, hit.len);
        });
      } else {
        const d = String(step.dir || "right").toLowerCase();
        const cands = computeLocalCandidatesForSelection(pos, d);
        const hit = cands.find(c => c.dir === d && String(c.slot) === String(step.slot || 1));
        if (hit) addSpan(hit.row, hit.col, hit.len);
      }
    }
  } else if (t === "fill_row" || t === "cursor_text" || t === "wait_text") {
    const q = t === "fill_row" ? step.match : step.text;
    const pos = findLbl(q, step.rows, step.occurrence);
    if (pos) addSpan(pos.r, pos.c, pos.c2 - pos.c + 1);
  }
  return cells;
}

function previewStepOnScreen(step) {
  document.querySelectorAll(".s-cell.f-step-preview").forEach(el => el.classList.remove("f-step-preview"));
  if (!step || !screenLines.length) return;
  const cells = resolveStepTargetCells(step);
  if (!cells.length) return;
  const set = new Set(cells);
  document.querySelectorAll("#screen-grid .s-cell").forEach(el => {
    if (set.has(`${el.dataset.r},${el.dataset.c}`)) el.classList.add("f-step-preview");
  });
}

/* ==================== v18.0 MULTI-SELECT, BULK OPS, NUMBER REORDER, INSPECT MATCH & HISTORY ==================== */
let selectedStepRefs = new Set();
let stepClipboard = [];
let lastSelMeta = { list: null, index: -1 };

function closeAllStepPopovers() {
  document.querySelectorAll(".step-popover.open").forEach(el => el.classList.remove("open"));
}

function getAllListsInSection(list) {
  const out = [];
  if (!Array.isArray(list)) return out;
  out.push(list);
  for (const s of list) {
    if (!s) continue;
    if (Array.isArray(s.thenSteps)) out.push(...getAllListsInSection(s.thenSteps));
    if (Array.isArray(s.elseSteps)) out.push(...getAllListsInSection(s.elseSteps));
    if (Array.isArray(s.steps)) out.push(...getAllListsInSection(s.steps));
  }
  return out;
}

function getSelectedStepsInOrder() {
  const root = getActiveStepList();
  if (!root) return [];
  const res = [];
  for (const lst of getAllListsInSection(root)) {
    lst.forEach((s, i) => {
      if (selectedStepRefs.has(s)) res.push({ list: lst, index: i, step: s });
    });
  }
  return res;
}

function pruneSelectionToActiveSection() {
  const root = getActiveStepList();
  if (!root) { selectedStepRefs.clear(); return; }
  const alive = new Set();
  for (const lst of getAllListsInSection(root)) {
    for (const s of lst) alive.add(s);
  }
  for (const s of Array.from(selectedStepRefs)) {
    if (!alive.has(s)) selectedStepRefs.delete(s);
  }
}

function syncBulkBar() {
  pruneSelectionToActiveSection();
  const bar = document.getElementById("bulk-action-bar");
  const cntLbl = document.getElementById("bulk-count-lbl");
  const pasteBtn = document.getElementById("btn-paste-steps");
  const selAllBtn = document.getElementById("btn-sel-all-steps");
  const bulkSelAllBtn = document.getElementById("btn-bulk-sel-all");
  const root = getActiveStepList();
  const nSel = selectedStepRefs.size;

  if (bar) bar.classList.toggle("active", Boolean(root && nSel > 0));
  if (cntLbl) cntLbl.textContent = `${nSel} selected`;
  if (pasteBtn) {
    pasteBtn.style.display = (root && stepClipboard.length > 0) ? "inline-flex" : "none";
    pasteBtn.textContent = `Paste (${stepClipboard.length})`;
  }
  if (root) {
    const allTopSelected = root.length > 0 && root.every(s => selectedStepRefs.has(s));
    const lbl = allTopSelected ? "Unselect All" : "Select All";
    if (selAllBtn) selAllBtn.textContent = lbl;
    if (bulkSelAllBtn) bulkSelAllBtn.textContent = lbl;
  }
}

function onStepSelectToggle(list, idx, step, shiftKey) {
  if (shiftKey && lastSelMeta.list === list && lastSelMeta.index >= 0 && lastSelMeta.index < list.length) {
    const a = Math.min(lastSelMeta.index, idx);
    const b = Math.max(lastSelMeta.index, idx);
    for (let i = a; i <= b; i++) selectedStepRefs.add(list[i]);
  } else {
    if (selectedStepRefs.has(step)) selectedStepRefs.delete(step);
    else selectedStepRefs.add(step);
  }
  lastSelMeta = { list, index: idx };
  renderEditor();
}

function toggleSelectAllSteps() {
  const root = getActiveStepList();
  if (!root || !root.length) return;
  const allSel = root.every(s => selectedStepRefs.has(s));
  if (allSel) {
    selectedStepRefs.clear();
  } else {
    root.forEach(s => selectedStepRefs.add(s));
  }
  lastSelMeta = { list: root, index: root.length - 1 };
  renderEditor();
}

function clearStepSelection() {
  selectedStepRefs.clear();
  lastSelMeta = { list: null, index: -1 };
  renderEditor();
}

function copySelectedSteps() {
  const picked = getSelectedStepsInOrder();
  if (!picked.length) { toast("Pilih minimal 1 kartu langkah dulu untuk disalin.", true); return; }
  stepClipboard = picked.map(p => JSON.parse(JSON.stringify(p.step)));
  syncBulkBar();
  toast(`${stepClipboard.length} langkah disalin ke clipboard — klik Paste di section mana saja (Ctrl+V).`);
}

function pasteClipboardSteps() {
  if (!stepClipboard.length) { toast("Clipboard langkah masih kosong.", true); return; }
  const target = getEffectiveTargetList();
  if (!target) { toast("Buka section [SETUP], [LOOP], [END], [ON_ERROR], atau [SUB] untuk menempel langkah.", true); return; }
  const clones = stepClipboard.map(s => JSON.parse(JSON.stringify(s)));
  pushUndoSnapshot();
  // Jika ada kartu yang sedang dipilih di list target, tempel tepat di bawah kartu terpilih terakhir
  let insertAt = target.length;
  for (let i = target.length - 1; i >= 0; i--) {
    if (selectedStepRefs.has(target[i])) { insertAt = i + 1; break; }
  }
  target.splice(insertAt, 0, ...clones);
  selectedStepRefs.clear();
  clones.forEach(c => selectedStepRefs.add(c));
  renderEditor();
  onAfterStepChange();
  toast(`${clones.length} langkah ditempel pada posisi #${insertAt + 1}.`);
}

function duplicateSelectedSteps() {
  const picked = getSelectedStepsInOrder();
  if (!picked.length) return;
  pushUndoSnapshot();
  const byList = new Map();
  for (const p of picked) {
    if (!byList.has(p.list)) byList.set(p.list, []);
    byList.get(p.list).push(p);
  }
  const newClones = [];
  for (const [lst, items] of byList.entries()) {
    const lastIdx = items[items.length - 1].index;
    const clones = items.map(it => JSON.parse(JSON.stringify(it.step)));
    lst.splice(lastIdx + 1, 0, ...clones);
    newClones.push(...clones);
  }
  selectedStepRefs.clear();
  newClones.forEach(c => selectedStepRefs.add(c));
  renderEditor();
  onAfterStepChange();
  toast(`${newClones.length} langkah berhasil diduplikasi.`);
}

function toggleSelectedStepsEnabled() {
  const picked = getSelectedStepsInOrder();
  if (!picked.length) return;
  pushUndoSnapshot();
  const anyActive = picked.some(p => !p.step.disabled);
  picked.forEach(p => { p.step.disabled = anyActive; });
  renderEditor();
  onAfterStepChange();
  toast(`${picked.length} langkah ${anyActive ? "dinonaktifkan sementara (OFF)" : "diaktifkan kembali"}.`);
}

function deleteSelectedSteps() {
  const picked = getSelectedStepsInOrder();
  if (!picked.length) return;
  if (picked.length > 1 && !confirm(`Hapus ${picked.length} langkah yang sedang diblok sekaligus? (Bisa dibatalkan dengan Ctrl+Z)`)) return;
  pushUndoSnapshot();
  for (let i = picked.length - 1; i >= 0; i--) {
    const p = picked[i];
    const curIdx = p.list.indexOf(p.step);
    if (curIdx >= 0) p.list.splice(curIdx, 1);
  }
  selectedStepRefs.clear();
  renderEditor();
  onAfterStepChange();
  toast(`${picked.length} langkah dihapus (Ctrl+Z untuk batal).`);
}

function runSelectedStepsInDesigner() {
  const picked = getSelectedStepsInOrder();
  if (!picked.length) return;
  const steps = picked.map(p => p.step).filter(s => !s.disabled);
  runStepsInDesigner(steps, `SELECTED_${steps.length}`);
}

function reorderStepToNumber(list, fromIdx, targetNum1Based) {
  if (!Array.isArray(list) || fromIdx < 0 || fromIdx >= list.length) return;
  const toIdx = Math.max(0, Math.min(list.length - 1, targetNum1Based - 1));
  if (toIdx === fromIdx) return;
  pushUndoSnapshot();
  const [moved] = list.splice(fromIdx, 1);
  list.splice(toIdx, 0, moved);
  renderEditor();
  onAfterStepChange();
  toast(`Kartu #${fromIdx + 1} dipindahkan ke posisi #${toIdx + 1}.`);
}

function moveSelectedStepsToNumber() {
  const root = getActiveStepList();
  if (!root || !root.length) return;
  const topPicked = root.filter(s => selectedStepRefs.has(s));
  if (!topPicked.length) { toast("Fitur Move to # berlaku untuk kartu yang diblok pada level utama section ini.", true); return; }
  const maxPos = root.length - topPicked.length + 1;
  const ans = prompt(`Pindahkan ${topPicked.length} kartu terpilih ke nomor urut mulai dari (1–${maxPos}):`, "1");
  if (ans === null) return;
  const targetNum = parseInt(ans, 10);
  if (isNaN(targetNum) || targetNum < 1 || targetNum > maxPos) {
    toast(`Masukkan nomor urut antara 1 dan ${maxPos}.`, true);
    return;
  }
  pushUndoSnapshot();
  const remaining = root.filter(s => !selectedStepRefs.has(s));
  remaining.splice(targetNum - 1, 0, ...topPicked);
  root.splice(0, root.length, ...remaining);
  renderEditor();
  onAfterStepChange();
  toast(`${topPicked.length} kartu dipindahkan mulai posisi #${targetNum}.`);
}

function inspectStepMatchOnScreen(step) {
  if (!screenLines.length) {
    toast("Layar Screen Picker belum di-capture. Klik 'Capture' di panel kanan Screen Picker 5250 dulu.", true);
    return;
  }
  previewStepOnScreen(step);
  const t = step.type || "";
  const parseRowRange = (spec) => {
    const s = String(spec || "").trim();
    if (!s) return [1, screenLines.length];
    const m = s.match(/^(\d+)\s*-\s*(\d+)$/);
    if (m) return [Math.max(1, parseInt(m[1], 10)), Math.min(screenLines.length, parseInt(m[2], 10))];
    if (/^\d+$/.test(s)) { const v = Math.max(1, Math.min(screenLines.length, parseInt(s, 10))); return [v, v]; }
    return [1, screenLines.length];
  };
  const findLbl = (lbl, rowsSpec, occSpec) => {
    const q = String(lbl || "").trim();
    if (!q) return null;
    const [r1, r2] = parseRowRange(rowsSpec);
    const hits = [];
    for (let r = r1; r <= r2; r++) {
      const ln = screenLines[r - 1] || "";
      const c0 = ln.toLowerCase().indexOf(q.toLowerCase());
      if (c0 >= 0) hits.push({ r, c: c0 + 1, c2: c0 + q.length });
    }
    if (!hits.length) return null;
    const occ = String(occSpec || "1").trim().toLowerCase();
    if (occ === "last") return hits[hits.length - 1];
    const n = parseInt(occ, 10);
    return hits[Math.max(0, Math.min(hits.length - 1, (isNaN(n) ? 1 : n) - 1))];
  };

  if (t === "fill" || t === "read_near" || t === "focus") {
    const pos = findLbl(step.label, step.rows, step.occurrence);
    if (!pos) {
      toast(`Inspect Match: Label "${step.label || ""}" TIDAK ditemukan di layar Screen Picker saat ini.`, true);
      return;
    }
    if (t === "fill" && Array.isArray(step.slots) && step.slots.length) {
      const foundList = step.slots.filter(sl => !sl.disabled).map(sl => {
        const d = String(sl.dir || "right").toLowerCase();
        const cands = computeLocalCandidatesForSelection(pos, d);
        const hit = cands.find(c => c.dir === d && String(c.slot) === String(sl.slot || 1));
        return hit ? `${d}#${sl.slot}: R${hit.row}C${hit.col}(${hit.len})` : `${d}#${sl.slot}: NOT FOUND`;
      });
      toast(`Inspect Match "${step.label}" (Row ${pos.r}): ${foundList.join(" | ")}`);
      return;
    }
    const d = String(step.dir || "right").toLowerCase();
    const slNo = String(step.slot || 1);
    const cands = computeLocalCandidatesForSelection(pos, d);
    const hit = cands.find(c => c.dir === d && String(c.slot) === slNo);
    if (!hit) {
      toast(`Inspect Match: Label "${step.label}" ditemukan di Baris ${pos.r}, tetapi Field #${slNo} arah ${d.toUpperCase()} tidak ditemukan di baris yang sama.`, true);
      return;
    }
    const curVal = (screenLines[hit.row - 1] || "").slice(hit.col - 1, hit.col - 1 + hit.len).trim();
    toast(`Inspect Match OK: Row ${hit.row}, Col ${hit.col} (Len ${hit.len}, ${hit.spec || "ALPHA"}, isi layar: "${curVal}")`);
    return;
  }
  if (t === "fill_row" || t === "cursor_text") {
    const q = t === "fill_row" ? step.match : step.text;
    const firstTok = String(q || "").split("|")[0];
    const pos = findLbl(firstTok, step.rows, step.occurrence);
    if (!pos) {
      toast(`Inspect Match: Teks "${q || ""}" TIDAK ditemukan pada layar saat ini.`, true);
      return;
    }
    toast(`Inspect Match OK: "${firstTok}" ditemukan pada Baris ${pos.r}, Kolom ${pos.c}–${pos.c2}.`);
  }
}

async function openConfigHistoryModal() {
  const p = cfgObj?.filePath || "";
  if (!p) { toast("Simpan workflow terlebih dahulu agar riwayat versi mulai tercatat.", true); return; }
  openModal("history-modal");
  const wrap = document.getElementById("history-list-wrap");
  wrap.innerHTML = '<div style="padding:14px;color:var(--muted);">Memuat riwayat versi...</div>';
  const r = await api("/api/configs/history", { path: p });
  if (r.status !== "OK") {
    wrap.innerHTML = `<div style="padding:14px;color:#f87171;">${escAttr(r.msg || "Gagal memuat riwayat.")}</div>`;
    return;
  }
  const items = r.items || [];
  if (!items.length) {
    wrap.innerHTML = '<div style="padding:18px;text-align:center;color:var(--muted);">Belum ada riwayat cadangan untuk workflow ini. Riwayat akan dibuat otomatis setiap kali Anda menyimpan perubahan baru.</div>';
    return;
  }
  wrap.innerHTML = items.map(it => `
    <div style="background:#0d1526;border:1px solid var(--border);border-radius:7px;padding:9px 11px;margin-top:7px;">
      <div class="row" style="justify-content:space-between;gap:8px;flex-wrap:wrap;">
        <div>
          <b>&#128340; ${escAttr(it.timestamp)}</b>
          <span class="badge" style="margin-left:6px;">${it.lines} lines &middot; ${Math.max(1, Math.round(it.size / 1024))} KB</span>
        </div>
        <button class="btn btn-sm btn-primary" onclick="restoreConfigVersion('${escJsStr(it.id)}')" title="Kembalikan workflow ke versi cadangan ini (versi aktif tetap dicadangkan)">Restore</button>
      </div>
      <div style="margin-top:5px;font-family:Consolas,monospace;font-size:11px;color:var(--muted);overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${escAttr(it.preview || "")}</div>
    </div>`).join("");
}

async function restoreConfigVersion(histId) {
  const p = cfgObj?.filePath || "";
  if (!p) return;
  if (!confirm("Kembalikan workflow aktif ke versi riwayat ini? (Versi saat ini tetap akan dicadangkan otomatis di History.)")) return;
  const r = await api("/api/configs/restore", { path: p, hist_id: histId });
  if (r.status !== "OK") { toast(r.msg || "Gagal mengembalikan versi.", true); return; }
  cfgObj = r.cfg;
  isDirty = false;
  selectedStepRefs.clear();
  closeModal("history-modal");
  renderSubList();
  renderEditor();
  syncAllButtonStates();
  refreshRawPreview();
  toast("Workflow berhasil dikembalikan dari Version History.");
}

function initV18DesignerShortcuts() {
  document.addEventListener("click", (e) => {
    if (!e.target.closest(".step-menu-wrap")) closeAllStepPopovers();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      closeAllStepPopovers();
      if (selectedStepRefs.size > 0 && !document.querySelector(".cmdk-open")) clearStepSelection();
      return;
    }
    const tag = (document.activeElement?.tagName || "").toUpperCase();
    if (["INPUT", "TEXTAREA", "SELECT"].includes(tag)) return;
    if (!document.getElementById("view-designer")?.classList.contains("active")) return;
    if (e.ctrlKey && e.key.toLowerCase() === "c" && selectedStepRefs.size > 0) {
      e.preventDefault(); copySelectedSteps();
    } else if (e.ctrlKey && e.key.toLowerCase() === "v" && stepClipboard.length > 0 && getActiveStepList()) {
      e.preventDefault(); pasteClipboardSteps();
    } else if (e.key === "Delete" && selectedStepRefs.size > 0) {
      e.preventDefault(); deleteSelectedSteps();
    }
  });
}

/* ==================== v22.6 SCREEN ACTIVITY TRACE REPLAY VIEWER ==================== */
let traceFramesAll = [];
let traceFilteredFrames = [];
let traceActiveIdx = 0;
let traceCurrentPath = "";

async function openScreenTraceModal(preferPath = "") {
  openModal("trace-viewer-modal");
  await refreshTraceFileList(preferPath || traceCurrentPath || lastKnownTrace);
}

async function refreshTraceFileList(preferPath = "") {
  const sel = document.getElementById("trace-file-select");
  const r = await api("/api/monitor/trace_list");
  const items = (r && r.status === "OK" && Array.isArray(r.items)) ? r.items : [];
  const opts = items.map(it => {
    const kb = Math.max(1, Math.round((it.size_bytes || 0) / 1024));
    return `<option value="${escAttr(it.path)}">${escAttr(it.name)} (${kb} KB)</option>`;
  });
  if (preferPath && !items.some(it => it.path === preferPath)) {
    opts.unshift(`<option value="${escAttr(preferPath)}">${escAttr(preferPath.split(/[\\/]/).pop() || preferPath)}</option>`);
  }
  sel.innerHTML = opts.length ? opts.join("") : '<option value="">(Belum ada file trace)</option>';
  const target = preferPath || (items[0] ? items[0].path : "");
  if (target) {
    sel.value = target;
    await loadScreenTracePath(target);
  } else {
    traceFramesAll = []; traceFilteredFrames = []; traceActiveIdx = 0; traceCurrentPath = "";
    renderTraceFrameList();
  }
}

async function loadScreenTracePath(pathStr) {
  traceCurrentPath = String(pathStr || "").trim();
  const openBtn = document.getElementById("btn-trace-open-txt");
  if (openBtn) openBtn.disabled = !traceCurrentPath;
  if (!traceCurrentPath) {
    traceFramesAll = []; traceFilteredFrames = []; traceActiveIdx = 0;
    renderTraceFrameList();
    return;
  }
  const box = document.getElementById("trace-screen-box");
  if (box) box.textContent = "Memuat rekaman layar 24x80...";
  const r = await api("/api/monitor/trace_view", { path: traceCurrentPath });
  if (!r || r.status !== "OK") {
    traceFramesAll = []; traceFilteredFrames = []; traceActiveIdx = 0;
    if (box) box.textContent = (r && r.msg) ? r.msg : "Gagal memuat file trace.";
    renderTraceFrameList();
    return;
  }
  traceFramesAll = Array.isArray(r.frames) ? r.frames : [];
  traceActiveIdx = 0;
  const badge = document.getElementById("trace-count-badge");
  if (badge) badge.textContent = `${traceFramesAll.length} frames`;
  renderTraceFrameList();
}

function renderTraceFrameList() {
  const q = (document.getElementById("trace-search-input")?.value || "").trim().toLowerCase();
  const onlyErr = !!document.getElementById("trace-only-err")?.checked;
  traceFilteredFrames = traceFramesAll.filter(fr => {
    const stUp = String(fr.status || "OK").toUpperCase();
    const isErr = fr.phase === "ERROR" || (stUp !== "OK" && stUp !== "READY");
    if (onlyErr && !isErr) return false;
    if (!q) return true;
    const hay = `${fr.action || ""} ${fr.section || ""} ${fr.step_path || ""} ${fr.status || ""} ${(fr.lines || []).join("\n")}`.toLowerCase();
    return hay.includes(q);
  });
  if (traceActiveIdx >= traceFilteredFrames.length) traceActiveIdx = Math.max(0, traceFilteredFrames.length - 1);
  const listEl = document.getElementById("trace-frame-list");
  if (!traceFilteredFrames.length) {
    listEl.innerHTML = '<div class="hint" style="padding:16px;text-align:center;">Tidak ada frame cocok.</div>';
    renderActiveTraceFrame();
    return;
  }
  listEl.innerHTML = traceFilteredFrames.map((fr, idx) => {
    const stUp = String(fr.status || "OK").toUpperCase();
    const isErr = fr.phase === "ERROR" || (stUp !== "OK" && stUp !== "READY");
    const diffCnt = (fr.changed_rows || []).length;
    const badgeCol = isErr ? "var(--red)" : (fr.phase === "BEFORE" ? "var(--amber)" : "var(--accent)");
    return `<div class="trace-item ${idx === traceActiveIdx ? "active" : ""} ${isErr ? "is-err" : ""}" onclick="selectTraceFrame(${idx})">
      <div class="row" style="justify-content:space-between;gap:4px;">
        <span style="font-family:Consolas,monospace;font-weight:700;">#${String(fr.seq).padStart(4, "0")} <span style="color:${badgeCol};">${escAttr(fr.phase)}</span></span>
        <span style="font-size:10.5px;color:var(--muted);">${escAttr(fr.timestamp)} &middot; R${fr.row}</span>
      </div>
      <div style="font-family:Consolas,monospace;font-size:11px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin-top:2px;">${escAttr(fr.action)}</div>
      <div class="row" style="justify-content:space-between;margin-top:2px;font-size:10.5px;color:var(--muted);">
        <span>[${escAttr(fr.section)}] ${escAttr(fr.status)}</span>
        <span>${fr.unchanged ? "Same" : (diffCnt ? `Δ ${diffCnt} baris` : `${fr.elapsed_ms || 0}ms`)}</span>
      </div>
    </div>`;
  }).join("");
  renderActiveTraceFrame();
}

function selectTraceFrame(idx) {
  if (!traceFilteredFrames.length) return;
  traceActiveIdx = Math.max(0, Math.min(traceFilteredFrames.length - 1, idx));
  renderTraceFrameList();
}

function stepTraceFrame(dir) {
  if (!traceFilteredFrames.length) return;
  if (dir === "first") traceActiveIdx = 0;
  else if (dir === "last") traceActiveIdx = traceFilteredFrames.length - 1;
  else if (dir === "prev") traceActiveIdx = Math.max(0, traceActiveIdx - 1);
  else if (dir === "next") traceActiveIdx = Math.min(traceFilteredFrames.length - 1, traceActiveIdx + 1);
  renderTraceFrameList();
  const activeEl = document.querySelector("#trace-frame-list .trace-item.active");
  if (activeEl) activeEl.scrollIntoView({ block: "nearest" });
}

function renderActiveTraceFrame() {
  const metaEl = document.getElementById("trace-frame-meta");
  const boxEl = document.getElementById("trace-screen-box");
  const posEl = document.getElementById("trace-pos-lbl");
  const total = traceFilteredFrames.length;
  if (posEl) posEl.textContent = total ? `${traceActiveIdx + 1} / ${total}` : "0 / 0";
  if (!total) {
    if (metaEl) metaEl.innerHTML = '<span style="color:var(--muted);">Tidak ada frame terpilih.</span>';
    if (boxEl) boxEl.textContent = "Pilih file trace atau aktifkan Screen Trace (24x80) sebelum menjalankan RPA.";
    return;
  }
  const fr = traceFilteredFrames[traceActiveIdx];
  const hlDiff = !!document.getElementById("trace-hl-diff")?.checked;
  const changedSet = new Set(fr.changed_rows || []);
  const diffTxt = changedSet.size ? `Δ Baris berubah: ${[...changedSet].join(", ")}` : (fr.unchanged ? `Identik dgn #${fr.same_as_seq}` : "Frame awal / tanpa diff");
  if (metaEl) {
    metaEl.innerHTML = `<span><b>#${String(fr.seq).padStart(4, "0")}</b> &middot; <code>${escAttr(fr.action)}</code> &middot; [${escAttr(fr.section)}] ${escAttr(fr.step_path)}</span><span style="color:var(--amber);">${escAttr(fr.status)} &middot; ${fr.elapsed_ms || 0}ms &middot; ${escAttr(diffTxt)}</span>`;
  }
  const lines = Array.isArray(fr.lines) && fr.lines.length ? fr.lines : [""];
  boxEl.innerHTML = lines.map((ln, i) => {
    const rNo = i + 1;
    const isDiff = hlDiff && changedSet.has(rNo);
    return `<span class="trace-row ${isDiff ? "diff-changed" : ""}"><span class="trace-row-num">${String(rNo).padStart(2, "0")}|</span>${escAttr(ln)}</span>`;
  }).join("");
}

async function openCurrentTraceTxt() {
  if (!traceCurrentPath) return;
  const r = await api("/api/open_path", { path: traceCurrentPath });
  if (r && r.status !== "OK") toast(r.msg || "Gagal membuka file trace.", true);
}

document.addEventListener("keydown", (e) => {
  const m = document.getElementById("trace-viewer-modal");
  if (!m || m.style.display === "none") return;
  const tag = (document.activeElement?.tagName || "").toUpperCase();
  if (tag === "INPUT" || tag === "SELECT" || tag === "TEXTAREA") return;
  if (e.key === "ArrowLeft" || e.key === "ArrowUp") { e.preventDefault(); stepTraceFrame("prev"); }
  else if (e.key === "ArrowRight" || e.key === "ArrowDown") { e.preventDefault(); stepTraceFrame("next"); }
  else if (e.key === "Escape") { e.preventDefault(); closeModal("trace-viewer-modal"); }
});

/* INIT */
(async function initApp() {
  initTheme();
  initCmdKShortcut();
  initV18DesignerShortcuts();
  initDynamicLayoutResizers();
  initTerminalKeyboardListener();
  initVarAutocompleteListeners();
  await refreshConfigList();
  await refreshAuthAliases(false);
  await refreshMailProfilesCache(false);
  toggleDataModeUI();
  detectPcommSessions(true);
  loadSchedulesUI();
  pollRunnerStatus();
  syncAllButtonStates();
})();
</script>
</body>
</html>
"""