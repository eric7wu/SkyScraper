"""HTTP access to the external data providers."""

from urllib.parse import quote

import requests

REQUEST_TIMEOUT = 15
USER_AGENT = "SkyScraper/0.1 (local plane-spotting prototype)"


def _request(url: str, *, params: dict | None = None) -> requests.Response:
    response = requests.get(
        url,
        params=params,
        headers={"User-Agent": USER_AGENT},
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()
    return response


def fetch_icao_html(airport: str) -> str:
    title = quote(airport.strip().replace(" ", "_"), safe="_")
    response = _request(f"https://en.wikipedia.org/wiki/{title}")
    return response.text


def fetch_runway_payload(icao: str) -> object:
    response = _request(
        f"https://runway.airportdb.io/api/v1/runway/{icao}",
        params={"metarProvider": "aviationweather"},
    )
    return response.json()


def fetch_arrivals_html(airport: str) -> str:
    response = _request(f"https://www.flightaware.com/live/airport/{airport}")
    return response.text
