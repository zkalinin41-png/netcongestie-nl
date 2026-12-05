from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")
_EMOJI = re.compile("[\U0001f300-\U0001faff\u2600-\u27bf\u2190-\u21ff\u2b00-\u2bff\ufe0f]")


def test_quickstart_clones_then_runs_in_three_commands() -> None:
    match = re.search(r"## Quickstart\n.*?```bash\n(.*?)```", README, re.DOTALL)
    assert match is not None
    commands = [line for line in match.group(1).splitlines() if line.strip()]
    assert len(commands) <= 3
    assert commands[0].startswith("git clone https://github.com/zkalinin41-png/netcongestie-nl.git")
    assert any("netcongestie --demo" in command for command in commands)


def test_readme_has_no_emoji() -> None:
    assert _EMOJI.search(README) is None


def test_grade_method_is_described_as_unofficial() -> None:
    assert "not an official score" in README
