"""Compatibility exports and the command-line entry point."""

from cli import main
from services import (
    get_arrivals as getArrivals,
    get_icao as getICAO,
    get_runway_data as getPOI,
)

__all__ = ["getICAO", "getPOI", "getArrivals", "main"]


if __name__ == "__main__":
    main()
