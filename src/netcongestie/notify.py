"""Tell someone when a colour changed, using GitHub or a webhook you configure."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path

from netcongestie.errors import DataError
from netcongestie.history import read_change_lines
from netcongestie.textutil import as_str

_CAP = 30


def latest_colour_changes(root: Path) -> tuple[str | None, list[dict[str, object]]]:
    lines = read_change_lines(root)
    if not lines:
        return None, []
    last = lines[-1]
    if last.get("type") != "update":
        return as_str(last.get("retrieved_at")), []
    raw = last.get("colour_changes")
    if not isinstance(raw, list):
        return as_str(last.get("retrieved_at")), []
    events = [item for item in raw if isinstance(item, dict)]
    return as_str(last.get("retrieved_at")), events


def notify(root: Path, *, open_issue: bool) -> int:
    retrieved_at, events = latest_colour_changes(root)
    if not events:
        print("No colour changes to report.")
        return 0
    body = _body(retrieved_at, events)
    print(body)
    errors: list[str] = []
    webhook = os.environ.get("ALERT_WEBHOOK_URL", "").strip()
    if webhook:
        try:
            post_webhook(webhook, {"retrieved_at": retrieved_at, "colour_changes": events})
            print(f"Posted {len(events)} colour changes to the webhook.")
        except (DataError, OSError, ValueError) as exc:
            errors.append(str(exc))
    if open_issue:
        token = os.environ.get("GITHUB_TOKEN", "").strip()
        repository = os.environ.get("GITHUB_REPOSITORY", "").strip()
        if not token or not repository:
            errors.append("GITHUB_TOKEN or GITHUB_REPOSITORY is not set, so no issue was opened.")
        else:
            try:
                url = open_github_issue(repository, token, retrieved_at, events)
                print(f"Opened GitHub issue {url}")
            except (DataError, OSError, ValueError) as exc:
                errors.append(str(exc))
    if errors:
        for message in errors:
            print(f"error: {message}")
        return 1
    return 0


def post_webhook(url: str, payload: dict[str, object]) -> None:
    raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=raw,
        headers={"Content-Type": "application/json", "User-Agent": "netcongestie-nl"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            status = getattr(response, "status", 200)
    except urllib.error.URLError as exc:
        raise DataError(f"Alert webhook failed: {exc}.") from exc
    if isinstance(status, int) and status >= 400:
        raise DataError(f"Alert webhook returned HTTP {status}.")


def open_github_issue(
    repository: str,
    token: str,
    retrieved_at: str | None,
    events: list[dict[str, object]],
) -> str:
    title = f"Grid colour changes {retrieved_at or ''}".strip()
    payload = {"title": title, "body": _body(retrieved_at, events)}
    raw = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        f"https://api.github.com/repos/{repository}/issues",
        data=raw,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "User-Agent": "netcongestie-nl",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            body = response.read()
    except urllib.error.HTTPError as exc:
        raise DataError(f"GitHub issue was not opened: HTTP {exc.code}.") from exc
    except urllib.error.URLError as exc:
        raise DataError(f"GitHub issue was not opened: {exc}.") from exc
    parsed = json.loads(body.decode("utf-8"))
    if not isinstance(parsed, dict) or not isinstance(parsed.get("html_url"), str):
        raise DataError("GitHub did not return an issue URL.")
    return str(parsed["html_url"])


def _body(retrieved_at: str | None, events: list[dict[str, object]]) -> str:
    lines = [
        f"Colour changes in the snapshot retrieved at {retrieved_at or 'an unknown time'}.",
        "",
        "This is indicative. It is not a confirmation of transport capacity.",
        "",
    ]
    for event in events[:_CAP]:
        area = as_str(event.get("area_id")) or as_str(event.get("id")) or "area"
        operator = as_str(event.get("operator")) or ""
        direction = as_str(event.get("direction")) or ""
        before = event.get("before_status")
        after = event.get("after_status")
        lines.append(f"- {area} {operator} {direction}: {before} -> {after}")
    extra = len(events) - _CAP
    if extra > 0:
        lines.append(f"- {extra} more colour changes are in data/changes.jsonl and alerts.xml.")
    lines.append("")
    lines.append("Feed: https://zkalinin41-png.github.io/netcongestie-nl/alerts.xml")
    return "\n".join(lines)
