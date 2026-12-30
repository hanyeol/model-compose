"""Every module must at least compile.

Components are imported on demand, so a syntax error in one of them does not show
up until somebody uses it.
"""

from __future__ import annotations

from pathlib import Path

SOURCE_ROOT = Path(__file__).resolve().parents[2] / "src"


def test_all_modules_compile():
    broken = {}

    for path in sorted(SOURCE_ROOT.rglob("*.py")):
        try:
            compile(path.read_text(encoding="utf-8"), str(path), "exec")
        except SyntaxError as e:
            broken[path.relative_to(SOURCE_ROOT).as_posix()] = str(e)

    assert broken == {}
