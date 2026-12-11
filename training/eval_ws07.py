"""WS-07 evaluation harness for base vs. LoRA google/gemma-4-E4B-it."""
from __future__ import annotations

import os
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")

import argparse
import json
import sqlite3
from pathlib import Path

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

from compiler.catalog import Catalog
from compiler.compile import compile_spec

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_EVAL = ROOT / "data" / "eval_ws07.jsonl"
SAMPLE_DB = ROOT / "data" / "sample.sqlite"


def _extract_json(text: str) -> dict | None:
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        return None
    try:
        return json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        return None


def evaluate(
    model_id: str = "google/gemma-4-E4B-it",
    adapter_dir: Path | None = None,
    eval_path: Path = DEFAULT_EVAL,
    limit: int | None = None,
) -> dict[str, float]:
    cat = Catalog()
    con = sqlite3.connect(SAMPLE_DB)
    tokenizer = AutoTokenizer.from_pretrained(model_id, local_files_only=True)
    base = AutoModelForCausalLM.from_pretrained(
        model_id, dtype=torch.bfloat16, device_map="auto", use_kernels=False, local_files_only=True
    )
    model = PeftModel.from_pretrained(base, str(adapter_dir)) if adapter_dir else base
    model.eval()

    rows = [json.loads(line) for line in eval_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if limit:
        rows = rows[:limit]

    json_ok = compile_ok = exec_ok = exact_measure_ok = 0
    for r in rows:
        prompt_msgs = r["messages"][:2]
        prompt_text = tokenizer.apply_chat_template(prompt_msgs, tokenize=False, add_generation_prompt=True)
        inputs = tokenizer(prompt_text, return_tensors="pt").to(model.device)
        with torch.no_grad():
            out = model.generate(**inputs, max_new_tokens=768, do_sample=False)
        gen = tokenizer.decode(out[0][inputs["input_ids"].shape[1] :], skip_special_tokens=True)
        pred = _extract_json(gen)
        if pred is None:
            continue
        json_ok += 1
        try:
            compiled = compile_spec(cat, pred)
            compile_ok += 1
            for c in compiled:
                con.execute(c.sql, c.params).fetchall()
            exec_ok += 1
            pred_measures = [w.get("measure") for w in pred.get("widgets", [])]
            gold_spec = r["spec"] if "spec" in r else json.loads(r["spec_json"])
            gold_measures = [w.get("measure") for w in gold_spec.get("widgets", [])]
            if pred_measures == gold_measures:
                exact_measure_ok += 1
        except Exception:
            pass

    n = max(len(rows), 1)
    metrics = {
        "total": len(rows),
        "valid_json_rate": json_ok / n,
        "compile_rate": compile_ok / n,
        "exec_rate": exec_ok / n,
        "exact_measure_rate": exact_measure_ok / n,
    }
    print(json.dumps(metrics, indent=2))
    con.close()
    return metrics


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--model", default="google/gemma-4-E4B-it")
    p.add_argument("--adapter", type=Path, default=None)
    p.add_argument("--eval-path", type=Path, default=DEFAULT_EVAL)
    p.add_argument("--limit", type=int, default=None)
    cli = p.parse_args()
    evaluate(cli.model, cli.adapter, cli.eval_path, cli.limit)
