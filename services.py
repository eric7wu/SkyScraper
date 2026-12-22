"""Application services coordinating provider access and airport logic."""

from collections.abc import Callable
from typing import TypeVar

import requests

from airport_logic import (
    build_runway_data,
    normalize_airport_code,
    normalize_icao,
    parse_arrivals_html,
    parse_icao_html,
)
from data_sources import fetch_arrivals_html, fetch_icao_html, fetch_runway_payload

Result = TypeVar("Result")


class AirportDataError(Exception):
    """Raised when an external airport-data provider cannot be reached."""


def _fetch(source: str, operation: Callable[[], Result]) -> Result:
    try:
        return operation()
    except requests.RequestException as error:
        raise AirportDataError(f"{source} request failed: {error}") from error


def get_icao(airport: str) -> str:
    html = _fetch("Wikipedia", lambda: fetch_icao_html(airport))
    return parse_icao_html(airport, html)


def get_runway_data(icao: str) -> dict:
    code = normalize_icao(icao)
    payload = _fetch("AirportDB", lambda: fetch_runway_payload(code))
    return build_runway_data(code, payload)


def get_arrivals(airport: str) -> list[dict]:
    code = normalize_airport_code(airport)
    html = _fetch("FlightAware", lambda: fetch_arrivals_html(code))
    return parse_arrivals_html(code, html)
