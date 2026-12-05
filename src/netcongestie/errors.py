"""Errors a person can act on. The CLI prints these and does not dump a traceback."""

from __future__ import annotations


class DataError(ValueError):
    """A local file or an upstream payload cannot be used."""
