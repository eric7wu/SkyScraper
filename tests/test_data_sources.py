import unittest
from unittest.mock import Mock, patch

from data_sources import fetch_arrivals_html, fetch_icao_html, fetch_runway_payload


class DataSourceTests(unittest.TestCase):
    @patch("data_sources._request")
    def test_fetch_icao_html_uses_escaped_article_title(self, request):
        request.return_value = Mock(text="<html></html>")

        self.assertEqual(fetch_icao_html("New York City Airport"), "<html></html>")
        request.assert_called_once_with(
            "https://en.wikipedia.org/wiki/New_York_City_Airport"
        )

    @patch("data_sources._request")
    def test_fetch_runway_payload_uses_icao_and_weather_provider(self, request):
        response = Mock()
        response.json.return_value = {"runways": []}
        request.return_value = response

        self.assertEqual(fetch_runway_payload("KJFK"), {"runways": []})
        request.assert_called_once_with(
            "https://runway.airportdb.io/api/v1/runway/KJFK",
            params={"metarProvider": "aviationweather"},
        )

    @patch("data_sources._request")
    def test_fetch_arrivals_html_uses_airport_code(self, request):
        request.return_value = Mock(text="<table></table>")

        self.assertEqual(fetch_arrivals_html("JFK"), "<table></table>")
        request.assert_called_once_with("https://www.flightaware.com/live/airport/JFK")


if __name__ == "__main__":
    unittest.main()
