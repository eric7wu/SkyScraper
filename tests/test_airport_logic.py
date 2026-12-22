import unittest

from airport_logic import (
    build_runway_data,
    normalize_airport_code,
    normalize_icao,
    parse_arrivals_html,
    parse_icao_html,
)


def airport_payload(**overrides):
    payload = {
        "icao": "KAAA",
        "name": "Example Airport",
        "metar": "METAR KAAA 101200Z 09010KT",
        "wind_direction": 90,
        "wind_speed": 10,
        "runways": [
            {
                "length_ft": 6000,
                "le_ident": "09",
                "he_ident": "27",
                "he_latitude_deg": 40.0,
                "he_longitude_deg": -73.0,
                "he_heading_degT": 90,
            }
        ],
    }
    payload.update(overrides)
    return payload


class AirportLogicTests(unittest.TestCase):
    def test_normalizes_and_validates_airport_codes(self):
        self.assertEqual(normalize_icao("  kaaa "), "KAAA")
        self.assertEqual(normalize_airport_code(" jfk "), "JFK")
        self.assertEqual(normalize_airport_code("kjfk"), "KJFK")
        for value in ("", "JFK", "KJFKX", "K-JF"):
            with self.subTest(value=value), self.assertRaisesRegex(
                ValueError, "four-character"
            ):
                normalize_icao(value)
        for value in ("", "K", "KJFKX", "J-F"):
            with self.subTest(value=value), self.assertRaisesRegex(
                ValueError, "three- or four-character"
            ):
                normalize_airport_code(value)

    def test_parses_and_normalizes_icao(self):
        html = '<span class="nowrap"><span class="nickname">kjfk</span></span>'
        self.assertEqual(parse_icao_html("Kennedy Airport", html), "KJFK")

    def test_missing_icao_is_a_clear_error(self):
        with self.assertRaisesRegex(ValueError, "Could not find an ICAO code"):
            parse_icao_html("Unknown Airport", "<html><body>No code</body></html>")

    def test_builds_and_ranks_both_runway_ends(self):
        data = build_runway_data("KAAA", airport_payload())

        self.assertEqual(data["icao"], "KAAA")
        self.assertEqual(data["name"], "Example Airport")
        self.assertEqual(len(data["runway_ends"]), 2)
        self.assertEqual(data["runway_ends"][0]["runway"], "27")
        self.assertEqual(data["runway_ends"][0]["headwind_kt"], 10.0)
        self.assertEqual(data["runway_ends"][0]["crosswind_kt"], 0.0)
        self.assertEqual(data["runway_ends"][1]["headwind_kt"], -10.0)
        self.assertAlmostEqual(data["runway_ends"][0]["latitude"], 40.0)
        self.assertLess(data["runway_ends"][1]["longitude"], data["runway_ends"][0]["longitude"])

    def test_wind_components_cover_variable_and_calm_wind(self):
        cases = (
            ("VRB", 8, (None, None)),
            (None, 0, (0.0, 0.0)),
            (270, 10, (-10.0, 0.0)),
            (0, 10, (0.0, 10.0)),
        )
        for direction, speed, expected in cases:
            with self.subTest(direction=direction, speed=speed):
                result = build_runway_data(
                    "KAAA",
                    airport_payload(wind_direction=direction, wind_speed=speed),
                )
                end = next(row for row in result["runway_ends"] if row["runway"] == "27")
                self.assertEqual((end["headwind_kt"], end["crosswind_kt"]), expected)

    def test_skips_malformed_runways_but_rejects_all_invalid_geometry(self):
        data = build_runway_data(
            "KAAA",
            airport_payload(runways=[{}, airport_payload()["runways"][0]]),
        )
        self.assertEqual(len(data["runway_ends"]), 2)

        with self.assertRaisesRegex(ValueError, "invalid runway geometry"):
            build_runway_data("KAAA", airport_payload(runways=[{}]))

    def test_rejects_error_empty_and_non_object_provider_responses(self):
        cases = (
            ({"error": "Unknown airport"}, "Unknown airport"),
            ({"runways": []}, "no runway data"),
            ([], "Unexpected response"),
        )
        for payload, message in cases:
            with self.subTest(payload=payload), self.assertRaisesRegex(
                ValueError, message
            ):
                build_runway_data("KAAA", payload)

    def test_parses_arrivals_without_tbody(self):
        html = """
            <table data-type="enroute">
              <tr>
                <th>Ident</th><th>Type</th><th>From</th><th>Depart</th><th></th><th>Arrive</th>
              </tr>
              <tr>
                <td class="flight-ident"><span><a>ABC123</a></span></td>
                <td><span title="Example aircraft"><a>A320</a></span></td>
                <td><span title="Origin Airport (AAA)"></span></td>
                <td>12:00p</td><td></td><td>02:30p EDT</td>
              </tr>
            </table>
        """

        self.assertEqual(
            parse_arrivals_html("KJFK", html),
            [
                {
                    "flight": "ABC123",
                    "aircraft": "A320",
                    "aircraft_description": "Example aircraft",
                    "origin": "Origin Airport (AAA)",
                    "arrival_time": "02:30p EDT",
                }
            ],
        )

    def test_arrivals_fallbacks_and_empty_table(self):
        html = """
            <table data-type="enroute">
              <tr><td>too short</td></tr>
              <tr><td>no link</td><td></td><td></td><td></td><td></td><td>later</td></tr>
              <tr>
                <td><a>XYZ789</a></td><td></td><td>Regional Airport (XYZ)</td>
                <td></td><td></td><td>05:10p</td>
              </tr>
            </table>
        """
        arrivals = parse_arrivals_html("KJFK", html)
        self.assertEqual(len(arrivals), 1)
        self.assertEqual(arrivals[0]["aircraft"], "")
        self.assertEqual(arrivals[0]["aircraft_description"], "")
        self.assertEqual(arrivals[0]["origin"], "Regional Airport (XYZ)")
        self.assertEqual(parse_arrivals_html("KJFK", '<table data-type="enroute"></table>'), [])

    def test_missing_arrivals_table_is_a_clear_error(self):
        with self.assertRaisesRegex(ValueError, "did not provide an arrivals table"):
            parse_arrivals_html("KJFK", "<html><body>Unavailable</body></html>")


if __name__ == "__main__":
    unittest.main()
