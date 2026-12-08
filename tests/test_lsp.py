import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lsp_server.server import LanguageService  # noqa: E402


def test_lsp_completes_business_terms_ui_and_mathjson():
    svc = LanguageService()
    mv = [c["label"] for c in svc.complete("Market")]
    assert "Market Value" in mv

    ui = [c["label"] for c in svc.complete("kpi")]
    assert "kpi" in ui

    ops = [c["label"] for c in svc.complete("Div")]
    assert "Divide" in ops


def test_lsp_hover_and_diagnostics():
    svc = LanguageService()
    md = svc.hover("AUM")
    assert md is not None and "Market Value" in md

    diags = svc.diagnose_text('{"title": "x", "widgets": [{"id": "a", "type": "bar", "measure": "UnknownMetric"}]}')
    assert diags and "Unknown business term" in diags[0]["message"]
