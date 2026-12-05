"""Parsers for the capacity-map CSV exports."""

from __future__ import annotations

import csv
import io
from collections.abc import Mapping

from netcongestie.models import Postcode6Row, SupplyAreaRow

_VALID_CODES = {-1, 0, 1, 2, 3}
_MAX_WARNINGS = 12


def parse_float(value: str) -> float | None:
    """Parse a Dutch decimal (comma) or an empty cell."""

    text = value.strip()
    if text == "":
        return None
    if any(char not in "0123456789,.-" for char in text):
        raise ValueError(text)
    if text.count(",") > 1:
        raise ValueError(text)
    return float(text.replace(",", "."))


def parse_year(value: str) -> int | None:
    number = parse_float(value)
    if number is None:
        return None
    if not number.is_integer():
        raise ValueError(value)
    year = int(number)
    if year < 1990 or year > 2200:
        raise ValueError(value)
    return year


def parse_postcodes(text: str) -> tuple[tuple[Postcode6Row, ...], tuple[str, ...]]:
    rows: list[Postcode6Row] = []
    warnings: list[str] = []
    skipped = 0
    reader = _open_csv(
        text,
        "postcode",
        {"postcode", "afname", "opwek", "RNB_postcode"},
    )
    try:
        raw_rows = list(reader)
    except csv.Error as exc:
        raise ValueError(f"The postcode file is not semicolon-separated CSV: {exc}.") from exc
    for raw in raw_rows:
        postcode = (raw.get("postcode") or "").strip()
        try:
            afname = _code(raw.get("afname") or "")
            opwek = _code(raw.get("opwek") or "")
        except ValueError:
            skipped += 1
            _warn(warnings, f"Skipped postcode {postcode or '?'} with a colour code outside -1..3.")
            continue
        operator = (raw.get("RNB_postcode") or "").strip()
        area_id = (raw.get("voedingsgebied_id") or "").strip()
        if operator == "":
            skipped += 1
            label = postcode or area_id or "?"
            _warn(warnings, f"Skipped row {label}: no operator.")
            continue
        if postcode == "":
            if area_id == "":
                skipped += 1
                _warn(warnings, "Skipped a row with no postcode and no supply-area id.")
                continue
        elif len(postcode) < 6 or not postcode[:4].isdigit():
            skipped += 1
            _warn(warnings, f"Skipped postcode {postcode}: it does not start with a PC4.")
            continue
        rows.append(
            Postcode6Row(
                postcode=postcode,
                afname=afname,
                opwek=opwek,
                supply_area_id=(raw.get("voedingsgebied_id") or "").strip(),
                supply_area_name=(raw.get("voedingsgebied_naam") or "").strip(),
                operator=operator,
                municipality=(raw.get("Gemeentenaam") or "").strip(),
                province=(raw.get("provincie") or "").strip(),
            )
        )
    if skipped > len(warnings):
        warnings.append(f"{skipped} postcode rows were skipped.")
    return tuple(rows), tuple(warnings)


def parse_supply_areas(text: str) -> tuple[tuple[SupplyAreaRow, ...], tuple[str, ...]]:
    rows: list[SupplyAreaRow] = []
    warnings: list[str] = []
    reader = _open_csv(text, "supply-area", {"voedingsgebied_id", "RNB"})
    try:
        raw_rows = list(reader)
    except csv.Error as exc:
        raise ValueError(f"The supply-area file is not semicolon-separated CSV: {exc}.") from exc
    for raw in raw_rows:
        area_id = (raw.get("voedingsgebied_id") or "").strip()
        operator = (raw.get("RNB") or "").strip()
        if area_id == "" or operator == "":
            _warn(warnings, "Skipped a supply-area row without an id or operator.")
            continue
        try:
            rows.append(
                SupplyAreaRow(
                    area_id=area_id,
                    year=parse_year(_cell(raw, "jaar")),
                    operator=operator,
                    province=_cell(raw, "provincie").strip(),
                    capacity_feed_in=_num(raw, "aanwezige_transportcapaciteit_invoeding"),
                    capacity_offtake=_num(raw, "aanwezige_transportcapaciteit_afname"),
                    required_feed_in=_num(raw, "benodigde_transportcapaciteit_invoeding"),
                    required_offtake=_num(raw, "benodigde_transportcapaciteit_afname"),
                    requests_feed_in=_num(raw, "unieke_verzoeken_invoeding"),
                    requests_offtake=_num(raw, "unieke_verzoeken_afname"),
                    queue_feed_in=_num(raw, "wachtrij_invoeding"),
                    queue_offtake=_num(raw, "wachtrij_afname"),
                    forecast_feed_in=_num(raw, "voorspelde_capaciteit_invoeding"),
                    forecast_offtake=_num(raw, "voorspelde_capaciteit_afname"),
                    info=_cell(raw, "info").strip(),
                    detail_url=_cell(raw, "congestie_url").strip(),
                    resolved_feed_in=parse_year(_cell(raw, "jaartal_opgelost_invoeding")),
                    resolved_offtake=parse_year(_cell(raw, "jaartal_opgelost_afname")),
                    period_start=_cell(raw, "start").strip(),
                    period_end=_cell(raw, "eind").strip(),
                    quarter=_cell(raw, "kwartaal").strip(),
                )
            )
        except ValueError as exc:
            _warn(warnings, f"Skipped supply area {area_id}: {exc}.")
    return tuple(rows), tuple(warnings)


def _open_csv(text: str, kind: str, required: set[str]) -> csv.DictReader[str]:
    if "\x00" in text:
        raise ValueError(f"The {kind} file is not a text CSV.")
    try:
        reader = csv.DictReader(io.StringIO(text), delimiter=";")
        names = list(reader.fieldnames or [])
    except csv.Error as exc:
        raise ValueError(f"The {kind} file is not semicolon-separated CSV: {exc}.") from exc
    if not names:
        raise ValueError(f"The {kind} file has no header row.")
    missing = sorted(required - set(names))
    if missing:
        raise ValueError(f"The {kind} file is missing required columns: {', '.join(missing)}.")
    return reader


def _cell(raw: Mapping[str, str | None], key: str) -> str:
    return raw.get(key) or ""


def _num(raw: Mapping[str, str | None], key: str) -> float | None:
    return parse_float(_cell(raw, key))


def _code(value: str) -> int:
    code = int(value.strip())
    if code not in _VALID_CODES:
        raise ValueError(code)
    return code


def _warn(warnings: list[str], message: str) -> None:
    if len(warnings) < _MAX_WARNINGS:
        warnings.append(message)
