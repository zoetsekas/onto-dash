"""Generate narration audio via ComfyUI (Kokoro TTS) and assemble the YouTube MP4.

Requires ComfyUI running on http://127.0.0.1:8188 with comfyui-kokoro and
ComfyUI-VideoHelperSuite, and the LLM already unloaded from VRAM.
"""
from __future__ import annotations

import json
import subprocess
import time
import urllib.parse
import urllib.request
from pathlib import Path

COMFY_URL = "http://127.0.0.1:8188"
COMFY_ROOT = Path(r"D:\projects\comfyui-projects")
ROOT = Path(__file__).resolve().parent.parent.parent
OUT_DIR = ROOT / "docs" / "youtube"

CHAPTERS = [
    (
        "ch01_arch",
        "workbench-initial.png",
        "Welcome to onto-dash, an open-source finance analytical dashboard system built around a strict rule: "
        "the LLM never writes SQL, never sees physical table names, and never writes UI code. "
        "Instead, it translates a finance analyst's request into a declarative JSON dashboard specification "
        "using governed business terms, and everything downstream is deterministic, testable code.",
    ),
    (
        "ch02_fibo",
        "ontology-tab.png",
        "Business terms, synonyms, and definitions live in an OWL and SKOS ontology aligned with EDM Council's FIBO standard, "
        "while R2RML maps those concepts to relational tables and joins. "
        "For complex financial math like Sharpe Ratios, Information Ratios, and annualized compound returns, "
        "we use a strict MathJSON subset that compiles safely into parameterized SQL with divide-by-zero guards and full column lineage.",
    ),
    (
        "ch03_lora",
        "workbench-info-ratio.png",
        "To run locally with low latency, we generated 2,400 compiler-verified training pairs and 120 held-out evaluation examples. "
        "On our 25-example WS-07 benchmark, base Gemma 4 E4B produced valid JSON 80 percent of the time, but zero percent compiled. "
        "After one epoch of LoRA fine-tuning on an RTX 5090, valid JSON, compiler pass rate, SQLite execution, "
        "and exact MathJSON measure accuracy all jumped from zero to 100 percent.",
    ),
    (
        "ch04_workbench",
        "prompt-builder.png",
        "Inside the Finance Analytical Dashboard workbench, analysts can pick from pre-defined prompts, "
        "use inline LSP autocomplete with arrow keys and Tab, or compose multi-widget queries visually in the Prompt Builder tab. "
        "You can also inspect the Ontology and R2RML tabs, tune temperature and ontology slice limits, "
        "and follow the four-step progress indicator from ontology retrieval to SQL compilation.",
    ),
    (
        "ch05_react",
        "workbench-generated.png",
        "Finally, the FastAPI backend executes the compiled SQL against SQLite and renders the live KPI cards, "
        "bar charts, and tables inside a single React, TypeScript, and Vite application, "
        "alongside the generated spec and SQL code for full auditability. "
        "Check out the full source code, ADRs, and LoRA pipeline on GitHub at zoetsekas slash onto-dash.",
    ),
]


def _post_prompt(workflow: dict) -> str:
    req = urllib.request.Request(
        f"{COMFY_URL}/prompt",
        data=json.dumps({"prompt": workflow}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read())["prompt_id"]


def _wait_history(prompt_id: str, timeout_s: int = 180) -> dict:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        with urllib.request.urlopen(f"{COMFY_URL}/history/{prompt_id}", timeout=10) as resp:
            hist = json.loads(resp.read())
        if prompt_id in hist and hist[prompt_id].get("status", {}).get("completed"):
            return hist[prompt_id]
        time.sleep(1.0)
    raise TimeoutError(f"ComfyUI prompt {prompt_id} timed out")


def _audio_duration(path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        text=True,
    )
    return float(out.strip())


def build() -> Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    comfy_workflow_bundle = {}
    seg_files: list[Path] = []

    for idx, (cid, img_name, text) in enumerate(CHAPTERS, start=1):
        tts_wf = {
            "1": {"class_type": "KokoroSpeaker", "inputs": {"speaker_name": "bm_george"}},
            "2": {"class_type": "KokoroGenerator", "inputs": {"text": text, "speaker": ["1", 0], "speed": 1.0, "lang": "English"}},
            "3": {"class_type": "SaveAudio", "inputs": {"audio": ["2", 0], "filename_prefix": f"onto_dash/{cid}"}},
        }
        comfy_workflow_bundle[cid] = tts_wf
        pid = _post_prompt(tts_wf)
        hist = _wait_history(pid)
        audio_info = hist["outputs"]["3"]["audio"][0]
        qs = urllib.parse.urlencode(
            {
                "filename": audio_info["filename"],
                "subfolder": audio_info.get("subfolder", ""),
                "type": audio_info.get("type", "output"),
            }
        )
        audio_path = OUT_DIR / f"{cid}.flac"
        urllib.request.urlretrieve(f"{COMFY_URL}/view?{qs}", audio_path)
        dur = _audio_duration(audio_path) + 0.6

        img_path = COMFY_ROOT / "input" / "onto_dash" / img_name
        seg_mp4 = OUT_DIR / f"{cid}.mp4"
        subprocess.run(
            [
                "ffmpeg", "-y",
                "-loop", "1", "-t", f"{dur:.2f}", "-i", str(img_path),
                "-i", str(audio_path),
                "-vf", "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=#0b1120,format=yuv420p",
                "-c:v", "libx264", "-r", "30", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", "-shortest",
                str(seg_mp4),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        audio_path.unlink(missing_ok=True)
        seg_files.append(seg_mp4)
        print(f"Built {cid}: {dur:.1f}s -> {seg_mp4.name}")

    # Save reproducible ComfyUI API workflow JSON (TTS + VHS_VideoCombine reference)
    vhs_wf = {
        "1": {"class_type": "LoadImage", "inputs": {"image": "onto_dash/workbench-generated.png"}},
        "2": {"class_type": "KokoroSpeaker", "inputs": {"speaker_name": "bm_george"}},
        "3": {"class_type": "KokoroGenerator", "inputs": {"text": CHAPTERS[0][2], "speaker": ["2", 0], "speed": 1.0, "lang": "English"}},
        "4": {
            "class_type": "VHS_VideoCombine",
            "inputs": {
                "images": ["1", 0],
                "audio": ["3", 0],
                "frame_rate": 1,
                "loop_count": 0,
                "filename_prefix": "video/onto_dash_demo",
                "format": "video/h264-mp4",
                "pix_fmt": "yuv420p",
                "crf": 19,
                "save_metadata": True,
                "trim_to_audio": False,
                "pingpong": False,
                "save_output": True,
            },
        },
    }
    (OUT_DIR / "comfyui_workflow_api.json").write_text(
        json.dumps({"tts_chapters": comfy_workflow_bundle, "vhs_video_template": vhs_wf}, indent=2),
        encoding="utf-8",
    )

    concat_txt = OUT_DIR / "concat.txt"
    concat_txt.write_text("\n".join(f"file '{p.name}'" for p in seg_files), encoding="utf-8")
    final_mp4 = OUT_DIR / "onto_dash_youtube.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(final_mp4)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    # Clean temporary segment files
    for p in seg_files:
        p.unlink(missing_ok=True)
    concat_txt.unlink(missing_ok=True)
    print(f"Final YouTube video ready: {final_mp4}")
    return final_mp4


if __name__ == "__main__":
    build()
