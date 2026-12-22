import unittest
from unittest.mock import patch

import requests

from services import (
    AirportDataError,
    get_arrivals,
    get_icao,
    get_runway_data,
)


class ServiceTests(unittest.TestCase):
    @patch(
        "services.fetch_icao_html",
        return_value='<span class="nowrap"><span class="nickname">kjfk</span></span>',
    )
    def test_icao_service_fetches_and_parses_html(self, fetch):
        self.assertEqual(get_icao("John F. Kennedy International Airport"), "KJFK")
        fetch.assert_called_once_with("John F. Kennedy International Airport")

    @patch("services.fetch_icao_html", side_effect=requests.Timeout("offline"))
    def test_icao_service_wraps_source_errors(self, fetch):
        with self.assertRaisesRegex(AirportDataError, "Wikipedia request failed"):
            get_icao("Unknown Airport")
        fetch.assert_called_once()

    @patch(
        "services.fetch_runway_payload",
        return_value={
            "icao": "KAAA",
            "name": "Example Airport",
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
        },
    )
    def test_runway_service_normalizes_code_and_builds_result(self, fetch):
        data = get_runway_data(" kaaa ")

        fetch.assert_called_once_with("KAAA")
        self.assertEqual(data["runway_ends"][0]["runway"], "27")

    @patch("services.fetch_runway_payload", side_effect=requests.HTTPError("offline"))
    def test_runway_service_wraps_source_errors(self, fetch):
        with self.assertRaisesRegex(AirportDataError, "AirportDB request failed"):
            get_runway_data("KAAA")
        fetch.assert_called_once_with("KAAA")

    @patch(
        "services.fetch_arrivals_html",
        return_value="""
            <table data-type="enroute">
              <tr><td><a>ABC123</a></td><td></td><td>Origin</td>
                <td></td><td></td><td>02:30p</td></tr>
            </table>
        """,
    )
    def test_arrivals_service_normalizes_code_and_parses_result(self, fetch):
        arrivals = get_arrivals(" jfk ")

        fetch.assert_called_once_with("JFK")
        self.assertEqual(arrivals[0]["flight"], "ABC123")

    @patch("services.fetch_arrivals_html", side_effect=requests.ConnectionError("offline"))
    def test_arrivals_service_wraps_source_errors(self, fetch):
        with self.assertRaisesRegex(AirportDataError, "FlightAware request failed"):
            get_arrivals("KJFK")
        fetch.assert_called_once_with("KJFK")

    @patch("services.fetch_runway_payload")
    def test_invalid_service_input_does_not_call_provider(self, fetch):
        with self.assertRaisesRegex(ValueError, "four-character ICAO"):
            get_runway_data("JFK")
        fetch.assert_not_called()


if __name__ == "__main__":
    unittest.main()
