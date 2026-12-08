"""Gradio ML Workbench for Gemma-4-E4B LoRA + FIBO + Compiler + React/Vite preview (ADR 0016)."""
from __future__ import annotations

import os
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")

import json
import os
import socket
import sqlite3
import threading
import time
from pathlib import Path

import gradio as gr
import torch
import uvicorn
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

from backend.app import app as fastapi_app
from compiler.catalog import Catalog, SpecError, UnknownTerm
from compiler.compile import compile_spec, interpretation
from lsp_server.server import LanguageService
from training.prompt_builder import build_messages, format_ontology_slice, retrieve_ontology_slice

ROOT = Path(__file__).resolve().parent.parent
SAMPLE_DB = ROOT / "data" / "sample.sqlite"
DEFAULT_MODEL = os.environ.get("ONTO_BASE_MODEL", "google/gemma-4-E4B-it")
DEFAULT_ADAPTER = Path(os.environ.get("ONTO_LORA_ADAPTER", str(ROOT / "checkpoints" / "gemma4-e4b-onto-dash-lora")))
def _pick_port(preferred: int = 8010) -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if s.connect_ex(("127.0.0.1", preferred)) != 0:
            return preferred
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


BACKEND_PORT = int(os.environ.get("ONTO_BACKEND_PORT", str(_pick_port(8010))))
WEB_URL = os.environ.get("ONTO_WEB_URL", f"http://127.0.0.1:{BACKEND_PORT}")

_cat = Catalog()
_lsp = LanguageService(_cat)
_model_cache: dict[str, object] = {}


def _start_backend_thread() -> None:
    def _run() -> None:
        uvicorn.run(fastapi_app, host="127.0.0.1", port=BACKEND_PORT, log_level="warning")

    t = threading.Thread(target=_run, daemon=True)
    t.start()
    time.sleep(0.8)


def _get_model(use_lora: bool):
    key = f"{DEFAULT_MODEL}::lora={use_lora and DEFAULT_ADAPTER.exists()}"
    if key not in _model_cache:
        tok = AutoTokenizer.from_pretrained(DEFAULT_MODEL, local_files_only=True)
        base = AutoModelForCausalLM.from_pretrained(
            DEFAULT_MODEL, dtype=torch.bfloat16, device_map="auto", use_kernels=False, local_files_only=True
        )
        if use_lora and DEFAULT_ADAPTER.exists():
            mdl = PeftModel.from_pretrained(base, str(DEFAULT_ADAPTER)).merge_and_unload()
        else:
            mdl = base
        mdl.eval()
        _model_cache[key] = (tok, mdl)
    return _model_cache[key]


def _extract_json(text: str) -> dict:
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise ValueError(f"Model did not emit JSON:\n{text}")
    return json.loads(text[start : end + 1])


def _generate_spec(
    tok,
    mdl,
    msgs: list[dict],
    temperature: float = 0.0,
    top_p: float = 0.95,
    max_new_tokens: int = 512,
) -> tuple[str, dict]:
    prompt_text = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
    inputs = tok(prompt_text, return_tensors="pt").to(mdl.device)
    gen_kwargs: dict = {"max_new_tokens": int(max_new_tokens)}
    if temperature and temperature > 0.0:
        gen_kwargs.update({"do_sample": True, "temperature": float(temperature), "top_p": float(top_p)})
    else:
        gen_kwargs["do_sample"] = False
    with torch.no_grad():
        out = mdl.generate(**inputs, **gen_kwargs)
    raw = tok.decode(out[0][inputs["input_ids"].shape[1] :], skip_special_tokens=True)
    return raw, _extract_json(raw)


STEPS = [
    "1. FIBO Ontology",
    "2. Gemma-4 LoRA",
    "3. R2RML Compiler",
    "4. React UI Preview",
]


def _render_stepper(active_idx: int, error: bool = False) -> str:
    """Render a horizontal step indicator (done / active / pending / error)."""
    nodes = []
    for i, label in enumerate(STEPS):
        if error and i == active_idx:
            circle_style = "background:#ef4444;border:2px solid #fca5a5;color:#fff;"
            text_style = "color:#fca5a5;font-weight:600;"
            glyph = "!"
        elif i < active_idx:
            circle_style = "background:#6366f1;border:2px solid #818cf8;color:#fff;"
            text_style = "color:#a5b4fc;font-weight:500;"
            glyph = "✓"
        elif i == active_idx:
            circle_style = "background:#0f172a;border:3px solid #38bdf8;color:#38bdf8;box-shadow:0 0 0 3px rgba(56,189,248,0.22);"
            text_style = "color:#38bdf8;font-weight:600;"
            glyph = str(i + 1)
        else:
            circle_style = "background:#1e293b;border:2px solid #334155;color:#64748b;"
            text_style = "color:#64748b;"
            glyph = str(i + 1)

        node = (
            f'<div style="display:flex;flex-direction:column;align-items:center;min-width:120px;z-index:1;">'
            f'<div style="width:28px;height:28px;border-radius:999px;display:flex;align-items:center;justify-content:center;font-size:12px;font-weight:700;{circle_style}">{glyph}</div>'
            f'<div style="margin-top:6px;font-size:12px;white-space:nowrap;{text_style}">{label}</div>'
            f"</div>"
        )
        nodes.append(node)
        if i < len(STEPS) - 1:
            line_color = "#6366f1" if i < active_idx else "#334155"
            nodes.append(
                f'<div style="flex:1;height:2px;background:{line_color};margin:14px -12px 0 -12px;min-width:24px;"></div>'
            )

    return (
        '<div style="display:flex;align-items:flex-start;justify-content:space-between;'
        'padding:12px 18px;border-radius:10px;background:#0f172a;border:1px solid #1e293b;">'
        + "".join(nodes)
        + "</div>"
    )


def _format_generated_code(spec: dict, compiled: list) -> str:
    """Render the generated React/spec + compiled SQL code for inspection."""
    sql_parts = []
    for w, c in zip(spec.get("widgets", []), compiled):
        sql_parts.append(f"-- Widget: {w['id']} ({w['type']})\n{c.sql}\n-- Params: {c.params}")
    tsx_snippet = (
        f"// Rendered by web/src/App.tsx + web/src/components/WidgetCard.tsx\n"
        f"const dashboardSpec = {json.dumps(spec, indent=2)};\n\n"
        f"/* Compiled SQL ({len(compiled)} widget queries) */\n"
        + "\n\n".join(sql_parts)
    )
    return tsx_snippet


def run_pipeline(
    request: str,
    use_lora: bool,
    temperature: float = 0.0,
    top_p: float = 0.95,
    max_new_tokens: int = 512,
    max_measures: int = 8,
    max_dimensions: int = 8,
):
    yield _render_stepper(0), "Retrieving FIBO/ontology slice...", gr.update(), gr.update(), gr.update(), gr.update()
    terms = retrieve_ontology_slice(_cat, request, max_measures=int(max_measures), max_dimensions=int(max_dimensions))
    slice_md = format_ontology_slice(terms)

    yield _render_stepper(1), slice_md, "Generating dashboard spec with Gemma-4-E4B...", gr.update(), gr.update(), gr.update()
    tok, mdl = _get_model(use_lora)
    msgs = build_messages(request, terms)
    raw, spec = _generate_spec(tok, mdl, msgs, temperature=temperature, top_p=top_p, max_new_tokens=max_new_tokens)

    yield _render_stepper(2), slice_md, json.dumps(spec, indent=2), "Validating & compiling spec to SQL...", gr.update(), gr.update()
    try:
        compiled = compile_spec(_cat, spec)
    except (SpecError, UnknownTerm) as first_err:
        retry_msgs = msgs + [
            {"role": "assistant", "content": raw},
            {"role": "user", "content": f"Compiler error: {first_err}\nFix the JSON spec and output ONLY valid JSON."},
        ]
        try:
            _, spec = _generate_spec(
                tok, mdl, retry_msgs, temperature=temperature, top_p=top_p, max_new_tokens=max_new_tokens
            )
            compiled = compile_spec(_cat, spec)
        except Exception as retry_err:
            yield (
                _render_stepper(2, error=True),
                slice_md,
                json.dumps(spec, indent=2),
                f"**Compiler rejected spec:** `{retry_err}`",
                f'<iframe src="{WEB_URL}/?ts={int(time.time())}" style="width:100%;height:680px;border:1px solid #334155;border-radius:10px;background:#0f172a;"></iframe>',
                f"// Compilation failed:\n// {retry_err}",
            )
            return

    yield _render_stepper(3), slice_md, json.dumps(spec, indent=2), "Executing SQL & updating React UI preview...", gr.update(), gr.update()

    import urllib.request

    req = urllib.request.Request(
        f"{WEB_URL}/api/preview",
        data=json.dumps({"spec": spec}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        resp.read()

    sql_blocks = []
    con = sqlite3.connect(SAMPLE_DB)
    try:
        for w, c in zip(spec["widgets"], compiled):
            rows = con.execute(c.sql, c.params).fetchall()
            sql_blocks.append(
                f"### {w['id']} ({interpretation(_cat, w)})\n"
                f"```sql\n{c.sql}\n```\n"
                f"Lineage: `{json.dumps(c.lineage)}` | Rows: {len(rows)}"
            )
    finally:
        con.close()

    iframe_html = (
        f'<iframe src="{WEB_URL}/?ts={int(time.time())}" '
        f'style="width:100%;height:680px;border:1px solid #334155;border-radius:10px;background:#0f172a;"></iframe>'
    )
    gen_code = _format_generated_code(spec, compiled)
    yield _render_stepper(4), slice_md, json.dumps(spec, indent=2), "\n\n".join(sql_blocks), iframe_html, gen_code


PRESET_PROMPTS = [
    (
        "Annualized Sharpe Ratio + AUM by GICS Sector",
        "Show me a KPI of annualized Sharpe ratio ((portfolio return minus risk-free rate) divided by daily volatility, multiplied by sqrt of 252) as of the latest valuation date, and a bar chart of AUM by GICS sector.",
    ),
    (
        "Volume-Weighted Avg Price (Top 10) + Avg MV per Position",
        "For the latest valuation date, show a bar chart of volume-weighted average price (market value divided by shares held) by ticker (top 10), and a KPI of market value divided by position count.",
    ),
    (
        "Information Ratio by Strategy + CAGR by Fund",
        "Build a risk-adjusted dashboard: a bar chart of information ratio ((portfolio return minus benchmark return) divided by tracking error) by investment strategy, and a table of annualized compound return ((1 + daily return) raised to (252 / position count) minus 1) by fund.",
    ),
    (
        "Return on Cost (%) + Unrealized PnL Trend",
        "Display a KPI of return on cost (unrealized PnL divided by book value times 100) as of the latest date, a line chart over time of unrealized PnL by As-of Date and strategy, and a table of market value by portfolio and ticker (top 10).",
    ),
    (
        "Equities AUM by Sector & Holdings Count",
        "Show me total AUM as of the latest valuation date, a bar chart of notional value by GICS sector for Equity asset class, and a table of holdings count by fund.",
    ),
]


def _autocomplete_head_html() -> str:
    items_json = json.dumps(_lsp.complete("", limit=200))
    return f"""
<style>
#onto-ac-popup {{
  position: fixed;
  z-index: 99999;
  background: #0f172a;
  border: 1px solid #38bdf8;
  border-radius: 8px;
  box-shadow: 0 10px 25px rgba(0,0,0,0.55);
  max-height: 260px;
  overflow-y: auto;
  min-width: 360px;
  max-width: 560px;
  display: none;
  font-family: Inter, system-ui, sans-serif;
}}
.onto-ac-row {{
  padding: 7px 12px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  cursor: pointer;
  border-bottom: 1px solid #1e293b;
  font-size: 13px;
  color: #e2e8f0;
}}
.onto-ac-row:last-child {{ border-bottom: none; }}
.onto-ac-row.active, .onto-ac-row:hover {{ background: #1e293b; }}
.onto-ac-detail {{ color: #94a3b8; font-size: 11px; margin-left: 8px; }}
.onto-ac-badge {{
  font-size: 10px;
  text-transform: uppercase;
  padding: 2px 7px;
  border-radius: 999px;
  background: #172554;
  color: #38bdf8;
  flex-shrink: 0;
}}
</style>
<script>
window.__ONTO_LSP_ITEMS = {items_json};
(function initOntoAutocomplete() {{
  let popup = null;
  let matches = [];
  let activeIdx = 0;

  function ensurePopup() {{
    if (!popup) {{
      popup = document.createElement("div");
      popup.id = "onto-ac-popup";
      document.body.appendChild(popup);
    }}
    return popup;
  }}

  function currentToken(ta) {{
    const pos = ta.selectionStart || 0;
    const before = ta.value.slice(0, pos);
    const m = before.match(/([A-Za-z0-9_@-]+)$/);
    return m ? {{ text: m[1], start: pos - m[1].length, end: pos }} : null;
  }}

  function accept(ta, item) {{
    const tok = currentToken(ta);
    const pos = ta.selectionStart || 0;
    const start = tok ? tok.start : pos;
    const end = tok ? tok.end : pos;
    const nextVal = ta.value.slice(0, start) + item.label + " " + ta.value.slice(end);
    const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, "value").set;
    setter.call(ta, nextVal);
    ta.dispatchEvent(new Event("input", {{ bubbles: true }}));
    const caret = start + item.label.length + 1;
    ta.setSelectionRange(caret, caret);
    hide();
  }}

  function hide() {{
    if (popup) popup.style.display = "none";
    matches = [];
    activeIdx = 0;
  }}

  function render(ta) {{
    const tok = currentToken(ta);
    if (!tok || tok.text.length < 1) {{ hide(); return; }}
    const q = tok.text.toLowerCase();
    matches = (window.__ONTO_LSP_ITEMS || [])
      .filter(it => it.label.toLowerCase().includes(q) || (it.detail || "").toLowerCase().includes(q))
      .sort((a, b) => {{
        const ap = a.label.toLowerCase().startsWith(q) ? 0 : 1;
        const bp = b.label.toLowerCase().startsWith(q) ? 0 : 1;
        return ap - bp || a.label.localeCompare(b.label);
      }})
      .slice(0, 8);
    if (!matches.length) {{ hide(); return; }}
    if (activeIdx >= matches.length) activeIdx = 0;

    const p = ensurePopup();
    const rect = ta.getBoundingClientRect();
    p.style.left = rect.left + "px";
    p.style.top = (rect.bottom + 4) + "px";
    p.style.width = Math.min(rect.width, 560) + "px";
    p.innerHTML = "";
    matches.forEach((it, i) => {{
      const row = document.createElement("div");
      row.className = "onto-ac-row" + (i === activeIdx ? " active" : "");
      row.innerHTML = `<span><strong>${{it.label}}</strong><span class="onto-ac-detail">${{it.detail}}</span></span><span class="onto-ac-badge">${{it.kind}}</span>`;
      row.addEventListener("mousedown", (e) => {{ e.preventDefault(); accept(ta, it); }});
      p.appendChild(row);
    }});
    p.style.display = "block";
  }}

  function attach() {{
    const ta = document.querySelector("#analyst-request-box textarea");
    if (!ta || ta.dataset.ontoAcBound) return;
    ta.dataset.ontoAcBound = "1";
    ta.addEventListener("input", () => {{ activeIdx = 0; render(ta); }});
    ta.addEventListener("keydown", (e) => {{
      if (!popup || popup.style.display !== "block" || !matches.length) return;
      if (e.key === "ArrowDown") {{
        e.preventDefault();
        activeIdx = (activeIdx + 1) % matches.length;
        render(ta);
      }} else if (e.key === "ArrowUp") {{
        e.preventDefault();
        activeIdx = (activeIdx - 1 + matches.length) % matches.length;
        render(ta);
      }} else if (e.key === "Tab" || e.key === "Enter") {{
        e.preventDefault();
        accept(ta, matches[activeIdx]);
      }} else if (e.key === "Escape") {{
        e.preventDefault();
        hide();
      }}
    }});
    ta.addEventListener("blur", () => setTimeout(hide, 150));
  }}

  const obs = new MutationObserver(attach);
  obs.observe(document.documentElement, {{ childList: true, subtree: true }});
  window.addEventListener("DOMContentLoaded", attach);
}})();
</script>
"""


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else f"# Missing file: {path}"


def _build_widget_clause(
    wtype: str,
    formula_mode: str,
    m1: str,
    m2: str,
    m3: str,
    const_val: str,
    by_dims: list[str],
    flt_dim: str,
    flt_op: str,
    flt_val: str,
    limit_n: int,
    current_prompt: str,
) -> str:
    if formula_mode == "Ratio (A / B)":
        metric_txt = f"({m1} divided by {m2})"
    elif formula_mode == "Spread (A - B)":
        metric_txt = f"({m1} minus {m2})"
    elif formula_mode == "Scaled Ratio ((A / B) * C)":
        c_txt = const_val.strip() or m3
        metric_txt = f"(({m1} divided by {m2}) multiplied by {c_txt})"
    elif formula_mode == "Sharpe-style (((A - B) / C) * sqrt(N))":
        n_txt = const_val.strip() or "252"
        metric_txt = f"((({m1} minus {m2}) divided by {m3}) multiplied by sqrt of {n_txt})"
    elif formula_mode == "Power / Compound ((1 + A) ^ (N / B) - 1)":
        n_txt = const_val.strip() or "252"
        metric_txt = f"((1 + {m1}) raised to ({n_txt} / {m2}) minus 1)"
    else:
        metric_txt = m1

    type_word = {"kpi": "a KPI", "bar": "a bar chart", "line": "a line chart over time", "table": "a table"}[wtype]
    clause = f"{type_word} of {metric_txt}"
    if by_dims and wtype != "kpi":
        clause += " by " + ", ".join(by_dims[:3])
    if flt_dim and flt_dim != "(None)" and flt_val.strip():
        op_phrase = "@latest" if flt_val.strip() == "@latest" else f"{flt_op} {flt_val.strip()}"
        clause += f" where {flt_dim} {op_phrase}" if op_phrase != "@latest" else f" as of the latest {flt_dim}"
    if limit_n and int(limit_n) > 0 and wtype in {"bar", "table"}:
        clause += f" (top {int(limit_n)})"

    base = current_prompt.strip().rstrip(".")
    if not base:
        return f"Show me {clause}."
    return f"{base}; and {clause}."


def build_ui() -> gr.Blocks:
    preset_map = dict(PRESET_PROMPTS)
    all_terms = _cat.all_terms()
    measures = all_terms["measures"]
    dimensions = all_terms["dimensions"]

    with gr.Blocks(title="Finance Analytical Dashboard") as demo:
        gr.Markdown("# Finance Analytical Dashboard (`gemma-4-E4B-it` + FIBO + MathJSON + React Preview)")
        with gr.Tabs() as tabs:
            with gr.Tab("Workbench", id="workbench"):
                with gr.Row():
                    preset_dd = gr.Dropdown(
                        label="Pre-defined Analyst Prompts",
                        choices=[label for label, _ in PRESET_PROMPTS],
                        value=PRESET_PROMPTS[0][0],
                    )
                with gr.Row():
                    req_box = gr.Textbox(
                        elem_id="analyst-request-box",
                        label="Finance Analyst Request (type to see inline LSP autocomplete • Up/Down to navigate • Tab/Enter to accept)",
                        value=PRESET_PROMPTS[0][1],
                        lines=3,
                    )
                preset_dd.change(lambda name: preset_map.get(name, ""), inputs=[preset_dd], outputs=[req_box])
                with gr.Row():
                    lora_chk = gr.Checkbox(label="Use Fine-Tuned LoRA Adapter (if present)", value=True)
                    run_btn = gr.Button("Generate Spec -> Compile -> Preview in React UI", variant="primary")
                with gr.Accordion("LLM & Retrieval Settings", open=False):
                    with gr.Row():
                        temp_sld = gr.Slider(0.0, 1.0, value=0.0, step=0.05, label="Temperature (0 = deterministic)")
                        top_p_sld = gr.Slider(0.1, 1.0, value=0.95, step=0.05, label="Top-p (when Temperature > 0)")
                        max_tok_sld = gr.Slider(128, 2048, value=512, step=64, label="Max New Tokens")
                    with gr.Row():
                        max_meas_sld = gr.Slider(2, 20, value=8, step=1, label="Ontology Slice: Max Measures")
                        max_dim_sld = gr.Slider(2, 20, value=8, step=1, label="Ontology Slice: Max Dimensions")
                with gr.Row():
                    stepper_out = gr.HTML(value=_render_stepper(0))

                with gr.Row():
                    with gr.Column(scale=1):
                        with gr.Accordion("Retrieved FIBO / Ontology Slice (Measures & Dimensions)", open=False):
                            slice_out = gr.Markdown()
                        spec_out = gr.Code(label="Generated Dashboard Spec (JSON)", language="json")
                        sql_out = gr.Markdown(label="Compiled SQL & Lineage")
                    with gr.Column(scale=1):
                        preview_out = gr.HTML(
                            label="React + Vite Dashboard Preview (ADR 0013)",
                            value=f'<iframe src="{WEB_URL}" style="width:100%;height:680px;border:1px solid #334155;border-radius:10px;"></iframe>',
                        )
                        code_out = gr.Code(
                            label="Generated Code (Dashboard Spec + Compiled SQL)",
                            language=None,
                            lines=16,
                            interactive=False,
                        )

                run_btn.click(
                    run_pipeline,
                    inputs=[req_box, lora_chk, temp_sld, top_p_sld, max_tok_sld, max_meas_sld, max_dim_sld],
                    outputs=[stepper_out, slice_out, spec_out, sql_out, preview_out, code_out],
                )

            with gr.Tab("Prompt Builder", id="prompt_builder"):
                gr.Markdown("### Guided Prompt Builder (Business Terms + Math Operations + UI Widgets)")
                with gr.Row():
                    pb_wtype = gr.Dropdown(label="Widget Type", choices=["kpi", "bar", "line", "table"], value="bar")
                    pb_mode = gr.Dropdown(
                        label="Math Operation",
                        choices=[
                            "Single Measure",
                            "Ratio (A / B)",
                            "Spread (A - B)",
                            "Scaled Ratio ((A / B) * C)",
                            "Sharpe-style (((A - B) / C) * sqrt(N))",
                            "Power / Compound ((1 + A) ^ (N / B) - 1)",
                        ],
                        value="Single Measure",
                    )
                with gr.Row():
                    pb_m1 = gr.Dropdown(label="Measure A", choices=measures, value=measures[0] if measures else None)
                    pb_m2 = gr.Dropdown(label="Measure B (for formula)", choices=measures, value=measures[1] if len(measures) > 1 else None)
                    pb_m3 = gr.Dropdown(label="Measure C (for 3-term formula)", choices=measures, value=measures[2] if len(measures) > 2 else None)
                    pb_const = gr.Textbox(label="Optional Constant (e.g. 252, 100)", value="", placeholder="Leave blank to use Measure C")
                with gr.Row():
                    pb_dims = gr.CheckboxGroup(label="Group By Dimensions (max 3)", choices=dimensions, value=[])
                with gr.Row():
                    pb_fdim = gr.Dropdown(label="Filter Dimension", choices=["(None)"] + dimensions, value="(None)")
                    pb_fop = gr.Dropdown(label="Operator", choices=["=", "!=", ">=", "<=", ">", "<", "in"], value="=")
                    pb_fval = gr.Textbox(label="Filter Value (e.g. @latest, Equity, AQA_BALANCED)", value="@latest")
                    pb_limit = gr.Number(label="Top-N Limit (0 = none)", value=0, precision=0)
                with gr.Row():
                    pb_append_btn = gr.Button("Append Widget Clause", variant="secondary")
                    pb_clear_btn = gr.Button("Clear Draft")
                    pb_send_btn = gr.Button("Send to Workbench ->", variant="primary")
                pb_draft = gr.Textbox(label="Composed Finance Analyst Prompt", lines=3, value="")

                pb_append_btn.click(
                    _build_widget_clause,
                    inputs=[pb_wtype, pb_mode, pb_m1, pb_m2, pb_m3, pb_const, pb_dims, pb_fdim, pb_fop, pb_fval, pb_limit, pb_draft],
                    outputs=[pb_draft],
                )
                pb_clear_btn.click(lambda: "", outputs=[pb_draft])
                pb_send_btn.click(
                    lambda txt: (txt, gr.Tabs(selected="workbench")),
                    inputs=[pb_draft],
                    outputs=[req_box, tabs],
                )

            with gr.Tab("Ontology"):
                gr.Markdown("### Finance Ontology (`ontology/finance.ttl`)")
                gr.Code(value=_read_text(ROOT / "ontology" / "finance.ttl"), language=None, lines=24, interactive=False)
                gr.Markdown("### Extracted FIBO Slice (`ontology/fibo_slice.ttl`)")
                gr.Code(value=_read_text(ROOT / "ontology" / "fibo_slice.ttl"), language=None, lines=20, interactive=False)

            with gr.Tab("R2RML"):
                gr.Markdown("### R2RML Table & Column Mappings (`mappings/finance.r2rml.ttl`)")
                gr.Code(value=_read_text(ROOT / "mappings" / "finance.r2rml.ttl"), language=None, lines=28, interactive=False)

            with gr.Tab("User Guide"):
                gr.Markdown(
                    """### How to Use Finance Analytical Dashboard

1. **Author a Request (Workbench or Prompt Builder):**
   - Pick a preset from **Pre-defined Analyst Prompts**, type directly in **Finance Analyst Request** (using inline LSP autocomplete with `Up`/`Down` and `Tab`/`Enter`), or compose multi-widget prompts in the **Prompt Builder** tab.
   - Adjust **LLM & Retrieval Settings** (temperature, top-p, max tokens, ontology slice size) if needed.
2. **Generate -> Compile -> Preview:**
   - Click **Generate Spec -> Compile -> Preview in React UI**.
   - Watch the 4-step progress indicator: `1. FIBO Ontology` -> `2. Gemma-4 LoRA` -> `3. R2RML Compiler` -> `4. React UI Preview`.
   - Inspect the generated **Dashboard Spec (JSON)**, **Compiled SQL & Lineage**, the live **React + Vite Dashboard**, and the **Generated Code** panel below it.

---

### How to Update the System

* **Add or edit business terms / measures / synonyms:**
  Edit `ontology/finance.ttl` (and optionally re-run `python -m ontology.fetch_fibo` to pull additional FIBO modules). Because terms are retrieved at runtime, **no LoRA retraining is required** for new synonyms, expressions, or compatible measures.
* **Change database tables, columns, or joins:**
  Edit `mappings/finance.r2rml.ttl` (and `data/build_sample_db.py` if updating the sample SQLite database, then run `python -m data.build_sample_db`). The LLM never sees R2RML or physical tables.
* **Extend dashboard widgets or MathJSON operators:**
  Update `spec/dashboard.schema.json`, `compiler/compile.py`, and `web/src/components/WidgetCard.tsx` (then rebuild the frontend with `cd web && npm run build`).
* **Regenerate training data & re-train the LoRA adapter:**
  ```powershell
  .\\.venv\\Scripts\\python.exe -m training.generate_dataset
  .\\.venv\\Scripts\\python.exe -m training.train_lora --epochs 1 --batch-size 1
  .\\.venv\\Scripts\\python.exe -m training.eval_ws07 --adapter checkpoints/gemma4-e4b-onto-dash-lora --limit 25
  ```
* **Run verification tests:**
  ```powershell
  .\\.venv\\Scripts\\python.exe -m pytest
  ```"""
                )
    return demo


if __name__ == "__main__":
    _start_backend_thread()
    ui = build_ui()
    ui.launch(server_name="127.0.0.1", server_port=7860, head=_autocomplete_head_html())
