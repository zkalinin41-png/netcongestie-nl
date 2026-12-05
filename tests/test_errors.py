from __future__ import annotations

import urllib.error
import urllib.request
from pathlib import Path

import pytest

from netcongestie.cli import main
from netcongestie.errors import DataError
from netcongestie.fetchers.capaciteitskaart import _decode
from netcongestie.parsing import parse_postcodes
from netcongestie.resources import load_json_bytes


def _text(capsys: pytest.CaptureFixture[str]) -> str:
    captured = capsys.readouterr()
    return captured.out + captured.err


def test_missing_snapshot_is_a_clear_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code = main(["--root", str(tmp_path), "lookup", "7471"])
    text = _text(capsys)
    assert code == 1
    assert "Traceback" not in text
    assert "No snapshot yet" in text


def test_malformed_manifest_is_a_clear_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    data = tmp_path / "data"
    data.mkdir()
    (data / "manifest.json").write_text("{", encoding="utf-8")
    code = main(["--root", str(tmp_path), "diff"])
    text = _text(capsys)
    assert code == 1
    assert "Traceback" not in text
    assert "Invalid JSON" in text


def test_malformed_upstream_names_the_missing_columns() -> None:
    with pytest.raises(ValueError, match="missing required columns"):
        parse_postcodes("<html>not a capacity map</html>\n")


def test_bad_encoding_is_a_clear_error() -> None:
    with pytest.raises(Exception, match="not valid UTF-8") as caught:
        _decode(b"\xff\xfe", "https://example.test/congestie_pc6.csv")
    assert "Traceback" not in str(caught.value)


def test_bad_pdok_json_is_a_clear_error() -> None:
    with pytest.raises(DataError, match="Invalid JSON"):
        load_json_bytes(b"{", source="PDOK")


def test_network_failure_is_a_clear_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def explode(*_args: object, **_kwargs: object) -> bytes:
        raise urllib.error.URLError("name resolution failed")

    monkeypatch.setattr(urllib.request, "urlopen", explode)
    monkeypatch.setattr("netcongestie.fetchers.http.time.sleep", lambda _seconds: None)
    code = main(["--root", str(tmp_path), "fetch"])
    text = _text(capsys)
    assert code == 1
    assert "Traceback" not in text
    assert "error:" in text
    assert "Failed to fetch" in text


def test_unexpected_error_has_no_traceback(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def boom(_root: Path) -> Path:
        raise RuntimeError("disk full")

    monkeypatch.setattr("netcongestie.cli.run_build", boom)
    code = main(["--root", "/tmp", "build"])
    text = _text(capsys)
    assert code == 1
    assert "Traceback" not in text
    assert "RuntimeError" in text
    assert "disk full" in text
