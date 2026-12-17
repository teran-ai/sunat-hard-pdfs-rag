import io
import sys

from src import config as cfg


def test_utf8_console_lets_a_cp1252_console_print_the_verdicts(monkeypatch):
    out, err = (io.TextIOWrapper(io.BytesIO(), encoding="cp1252") for _ in range(2))
    monkeypatch.setattr(sys, "stdout", out)
    monkeypatch.setattr(sys, "stderr", err)
    cfg.utf8_console()
    print("✅ ⚠️ ❌ «Q4»")
    out.flush()
    assert out.encoding == "utf-8" and err.encoding == "utf-8"
    assert out.buffer.getvalue().decode("utf-8").rstrip() == "✅ ⚠️ ❌ «Q4»"


def test_utf8_console_leaves_a_stream_without_reconfigure_alone(monkeypatch):
    monkeypatch.setattr(sys, "stdout", io.StringIO())
    cfg.utf8_console()
