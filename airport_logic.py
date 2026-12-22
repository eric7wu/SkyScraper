"""Pure validation, parsing, and runway calculations."""

from __future__ import annotations

import math
import re

from bs4 import BeautifulSoup


def normalize_icao(icao: str) -> str:
    code = icao.strip().upper()
    if not re.fullmatch(r"[A-Z0-9]{4}", code):
        raise ValueError("Enter a four-character ICAO airport code, such as KJFK.")
    return code


def normalize_airport_code(airport: str) -> str:
    code = airport.strip().upper()
    if not re.fullmatch(r"[A-Z0-9]{3,4}", code):
        raise ValueError("Enter a three- or four-character airport code, such as JFK or KJFK.")
    return code


def parse_icao_html(airport: str, html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    code = soup.select_one("span.nowrap span.nickname")
    if code is None or not code.get_text(strip=True):
        raise ValueError(f"Could not find an ICAO code on the Wikipedia page for {airport!r}.")
    return code.get_text(strip=True).upper()


def _destination_point(
    latitude: float, longitude: float, bearing_deg: float, distance_m: float
) -> tuple[float, float]:
    earth_radius_m = 6_371_000
    bearing = math.radians(bearing_deg)
    lat1 = math.radians(latitude)
    lon1 = math.radians(longitude)
    angular_distance = distance_m / earth_radius_m

    lat2 = math.asin(
        math.sin(lat1) * math.cos(angular_distance)
        + math.cos(lat1) * math.sin(angular_distance) * math.cos(bearing)
    )
    lon2 = lon1 + math.atan2(
        math.sin(bearing) * math.sin(angular_distance) * math.cos(lat1),
        math.cos(angular_distance) - math.sin(lat1) * math.sin(lat2),
    )
    return math.degrees(lat2), (math.degrees(lon2) + 540) % 360 - 180


def _wind_components(
    wind_direction: object, wind_speed: object, runway_heading: float
) -> tuple[float | None, float | None]:
    try:
        speed = float(wind_speed)
    except (TypeError, ValueError):
        return None, None

    if speed == 0:
        return 0.0, 0.0
    try:
        direction = float(wind_direction)
    except (TypeError, ValueError):
        return None, None

    difference = math.radians(direction - runway_heading)
    headwind = speed * math.cos(difference)
    crosswind = abs(speed * math.sin(difference))
    return round(headwind, 1), round(crosswind, 1)


def _build_runway_ends(
    runway: object, wind_direction: object, wind_speed: object
) -> list[dict]:
    if not isinstance(runway, dict):
        return []
    try:
        length_m = float(runway["length_ft"]) * 0.3048
        he_heading = float(runway["he_heading_degT"]) % 360
        he_latitude = float(runway["he_latitude_deg"])
        he_longitude = float(runway["he_longitude_deg"])
        le_ident = runway["le_ident"]
        he_ident = runway["he_ident"]
        le_latitude, le_longitude = _destination_point(
            he_latitude, he_longitude, (he_heading + 180) % 360, length_m
        )
    except (KeyError, TypeError, ValueError):
        return []

    return [
        _runway_end(
            le_ident,
            (he_heading + 180) % 360,
            le_latitude,
            le_longitude,
            wind_direction,
            wind_speed,
        ),
        _runway_end(he_ident, he_heading, he_latitude, he_longitude, wind_direction, wind_speed),
    ]


def _runway_end(
    identifier: object,
    heading: float,
    latitude: float,
    longitude: float,
    wind_direction: object,
    wind_speed: object,
) -> dict:
    headwind, crosswind = _wind_components(wind_direction, wind_speed, heading)
    return {
        "runway": str(identifier),
        "heading_deg": round(heading),
        "headwind_kt": headwind,
        "crosswind_kt": crosswind,
        "latitude": latitude,
        "longitude": longitude,
    }


def _runway_end_sort_key(end: dict) -> tuple[bool, float, float]:
    headwind = end["headwind_kt"]
    crosswind = end["crosswind_kt"]
    return (
        headwind is None,
        -(headwind or 0),
        crosswind if crosswind is not None else math.inf,
    )


def build_runway_data(icao: str, payload: object) -> dict:
    if not isinstance(payload, dict) or payload.get("error"):
        detail = (
            payload.get("error", "Unexpected response from AirportDB")
            if isinstance(payload, dict)
            else "Unexpected response from AirportDB"
        )
        raise ValueError(str(detail))
    if not isinstance(payload.get("runways"), list) or not payload["runways"]:
        raise ValueError(f"AirportDB returned no runway data for {icao}.")

    ends = [
        end
        for runway in payload["runways"]
        for end in _build_runway_ends(
            runway, payload.get("wind_direction"), payload.get("wind_speed")
        )
    ]

    if not ends:
        raise ValueError(f"AirportDB returned invalid runway geometry for {icao}.")
    ends.sort(key=_runway_end_sort_key)
    return {
        "icao": payload.get("icao", icao),
        "name": payload.get("name", icao),
        "metar": payload.get("metar"),
        "wind_direction": payload.get("wind_direction"),
        "wind_speed": payload.get("wind_speed"),
        "time": payload.get("time"),
        "runway_ends": ends,
    }


def parse_arrivals_html(airport: str, html: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    table = soup.find("table", attrs={"data-type": "enroute"})
    if table is None:
        raise ValueError(f"FlightAware did not provide an arrivals table for {airport}.")

    arrivals = []
    for row in table.find_all("tr"):
        cells = row.find_all("td")
        if len(cells) < 6:
            continue
        flight_link = cells[0].select_one("a")
        if flight_link is None:
            continue

        aircraft = cells[1].select_one("a")
        aircraft_span = aircraft.find_parent("span") if aircraft else None
        origin = cells[2].find("span", title=True)
        arrivals.append(
            {
                "flight": flight_link.get_text(strip=True),
                "aircraft": aircraft.get_text(strip=True) if aircraft else "",
                "aircraft_description": aircraft_span.get("title", "") if aircraft_span else "",
                "origin": origin.get("title", "") if origin else cells[2].get_text(" ", strip=True),
                "arrival_time": cells[5].get_text(" ", strip=True),
            }
        )
    return arrivals
