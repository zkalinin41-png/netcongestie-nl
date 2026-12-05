"""Small HTTP reader with retries. No API keys."""

from __future__ import annotations

import time
import urllib.error
import urllib.request

USER_AGENT = "netcongestie-nl/0.2 (+https://github.com/zkalinin41-png/netcongestie-nl)"


class FetchError(Exception):
    """A source could not be read."""


def read_url(url: str, *, timeout: int = 180) -> bytes:
    """GET a URL. Follows redirects the way urllib does, which matters here.

    The capacity-map download responds with a short-lived S3 redirect. Sending
    extra headers while following that redirect (as `curl -I -L` does) gets a
    403 from S3. A plain GET that follows the redirect works.
    """

    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "*/*"},
    )
    delay = 1.0
    last: Exception | None = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                body = response.read()
                if not isinstance(body, bytes):
                    raise FetchError(f"Unexpected response type from {url}.")
                return body
        except urllib.error.HTTPError as exc:
            last = exc
            if exc.code not in {429, 500, 502, 503, 504}:
                raise FetchError(f"HTTP {exc.code} from {url}.") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last = exc
        if attempt < 2:
            time.sleep(delay)
            delay *= 2
    raise FetchError(f"Failed to fetch {url}: {last}") from last
