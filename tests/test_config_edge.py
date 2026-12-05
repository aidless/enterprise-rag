"""2026-12-04 五问待办：非整数配置（top_k: 3.5）曾抛裸 ValueError。"""
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "hybrid"))
import hybrid_rag  # noqa: E402


def test_float_in_int_slot_falls_back_to_tbd():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "config").mkdir()
        (root / "config" / "bline.yaml").write_text("top_k: 3.5\nmax_chars: 200\n", encoding="utf-8")
        old = hybrid_rag.ROOT
        hybrid_rag.ROOT = str(root)
        try:
            cfg, tbd = hybrid_rag.load_config()
        finally:
            hybrid_rag.ROOT = old
    assert cfg["top_k"] == 3
    assert cfg["max_chars"] == 200
    assert "top_k" in tbd
