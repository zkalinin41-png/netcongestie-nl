"""Minimal MCP server over stdio. Tools answer from the local snapshot only."""

from __future__ import annotations

import json
import sys
from collections.abc import Mapping
from typing import BinaryIO

from netcongestie import __version__
from netcongestie.client import CongestionData
from netcongestie.errors import DataError

_TOOLS: tuple[dict[str, object], ...] = (
    {
        "name": "lookup_area",
        "description": (
            "Look up Dutch grid congestion for a postcode4, postcode6, municipality, "
            "or supply area. PC6 answers use the postcode4 rollup."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
    },
    {
        "name": "grid_room",
        "description": (
            "Say what the published colour implies for a megawatt request. "
            "The answer is indicative and is not a connection offer."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "postcode": {"type": "string"},
                "mw": {"type": "number"},
                "direction": {"type": "string", "enum": ["offtake", "feed_in"]},
            },
            "required": ["postcode", "mw"],
        },
    },
    {
        "name": "area_history",
        "description": "List recorded colour changes for a postcode or record id.",
        "inputSchema": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
    },
    {
        "name": "aggregates",
        "description": "Municipality and province grades. The grade is not an official score.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "screen_postcodes",
        "description": "Screen up to 500 postcodes and return a CSV report.",
        "inputSchema": {
            "type": "object",
            "properties": {"postcodes": {"type": "array", "items": {"type": "string"}}},
            "required": ["postcodes"],
        },
    },
)


def serve(data: CongestionData) -> None:
    """Speak Content-Length framed JSON-RPC on stdin and stdout."""

    reader = sys.stdin.buffer
    writer = sys.stdout.buffer
    while True:
        message = read_message(reader)
        if message is None:
            return
        response = handle(data, message)
        if response is not None:
            write_message(writer, response)


def handle(data: CongestionData, message: dict[str, object]) -> dict[str, object] | None:
    method = message.get("method")
    has_id = "id" in message
    request_id = message.get("id")
    if method == "notifications/initialized" or (not has_id and isinstance(method, str)):
        return None
    if not has_id:
        return None
    try:
        if method == "initialize":
            result: object = {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "netcongestie", "version": __version__},
            }
        elif method == "ping":
            result = {}
        elif method == "tools/list":
            result = {"tools": list(_TOOLS)}
        elif method == "tools/call":
            result = _call(data, message.get("params"))
        else:
            return _error(request_id, -32601, f"Unknown method: {method}")
    except (DataError, ValueError, OSError, KeyError, TypeError) as exc:
        return _error(request_id, -32000, str(exc))
    return {"jsonrpc": "2.0", "id": request_id, "result": result}


def _call(data: CongestionData, params: object) -> dict[str, object]:
    if not isinstance(params, dict):
        raise ValueError("tools/call needs an object params field.")
    name = params.get("name")
    arguments = params.get("arguments")
    if not isinstance(arguments, dict):
        arguments = {}
    text = _tool(data, name, arguments)
    return {"content": [{"type": "text", "text": text}], "isError": False}


def _tool(data: CongestionData, name: object, arguments: Mapping[str, object]) -> str:
    if name == "lookup_area":
        query = arguments.get("query")
        if not isinstance(query, str) or not query.strip():
            raise ValueError("lookup_area needs a query string.")
        found = data.lookup(query)
        return str(found["text"])
    if name == "grid_room":
        postcode = arguments.get("postcode")
        mw = arguments.get("mw")
        if (
            not isinstance(postcode, str)
            or isinstance(mw, bool)
            or not isinstance(mw, (int, float))
        ):
            raise ValueError("grid_room needs postcode and mw.")
        direction = arguments.get("direction")
        if direction is None:
            direction = "offtake"
        if not isinstance(direction, str):
            raise ValueError("direction must be offtake or feed_in.")
        answer = data.grid_room(postcode, float(mw), direction)
        return str(answer["text"])
    if name == "area_history":
        query = arguments.get("query")
        if not isinstance(query, str) or not query.strip():
            raise ValueError("area_history needs a query string.")
        return str(data.history(query)["text"])
    if name == "aggregates":
        payload = data.aggregates()
        provinces = payload.get("provinces")
        lines = [str(payload.get("method") or "")]
        if isinstance(provinces, list):
            for row in provinces:
                if isinstance(row, dict):
                    lines.append(
                        f"{row.get('name')}: grade {row.get('grade')} (mean {row.get('mean')})"
                    )
        return "\n".join(lines)
    if name == "screen_postcodes":
        postcodes = arguments.get("postcodes")
        if not isinstance(postcodes, list) or not postcodes:
            raise ValueError("screen_postcodes needs a postcodes array.")
        if len(postcodes) > 500:
            raise ValueError("Send at most 500 postcodes per call.")
        cells = [item for item in postcodes if isinstance(item, str)]
        if len(cells) != len(postcodes):
            raise ValueError("Every postcode must be a string.")
        body = "postcode\n" + "\n".join(cells) + "\n"
        return data.screen(body)
    raise ValueError(f"Unknown tool: {name}")


def _error(request_id: object, code: int, message: str) -> dict[str, object]:
    return {
        "jsonrpc": "2.0",
        "id": request_id,
        "error": {"code": code, "message": message},
    }


def read_message(reader: BinaryIO) -> dict[str, object] | None:
    headers: dict[str, str] = {}
    while True:
        line = reader.readline()
        if line == b"":
            return None
        if line in (b"\r\n", b"\n"):
            break
        text = line.decode("utf-8")
        if ":" not in text:
            raise DataError("MCP header has no colon.")
        key, value = text.split(":", 1)
        headers[key.strip().lower()] = value.strip()
    length_text = headers.get("content-length")
    if length_text is None or not length_text.isdigit():
        raise DataError("MCP message is missing Content-Length.")
    body = reader.read(int(length_text))
    payload = json.loads(body.decode("utf-8"))
    if not isinstance(payload, dict):
        raise DataError("MCP message is not a JSON object.")
    return {str(key): value for key, value in payload.items()}


def write_message(writer: BinaryIO, payload: dict[str, object]) -> None:
    raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    writer.write(f"Content-Length: {len(raw)}\r\n\r\n".encode("ascii") + raw)
    writer.flush()
