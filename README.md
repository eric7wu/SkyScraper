# SkyScraper

SkyScraper is a local Streamlit prototype for plane spotters. Given an ICAO
airport code, it displays METAR wind, runway-end wind components, approximate
runway-threshold positions on a map, and inbound/scheduled flights listed by
FlightAware.

The original `main.py` was a command-line Selenium scraper. It looked up ICAO
codes from Wikipedia, classified runway ends using labels on AirportDB's page,
and printed only one flight from FlightAware. The current code separates HTTP
access (`data_sources.py`), parsing and runway calculations (`airport_logic.py`),
service orchestration (`services.py`), and the CLI (`cli.py`). AirportDB's JSON
endpoint supplies runway data, and the arrivals parser handles FlightAware
tables that do not contain a `<tbody>`. `main.py` keeps the original function
names as compatibility exports.

Run locally:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
streamlit run app.py
```

Run tests:

```sh
python -m unittest discover -s tests -v
```

Enter an ICAO code such as `KJFK`. `main.py` also retains its original
command-line menu for quick experiments.

This is not yet a spot-location recommender: wind-favored runway ends are not
necessarily the runways in use, and threshold coordinates are not public
viewing locations. AirportDB and FlightAware availability, page structure, and
usage terms may change; the displayed arrivals are what FlightAware lists,
not a guaranteed live operational feed.
