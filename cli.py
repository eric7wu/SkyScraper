"""Command-line interface for SkyScraper."""

from services import AirportDataError, get_arrivals, get_icao, get_runway_data


def main() -> None:
    while True:
        airport = input("Input the airport code or Wikipedia title: ").strip()
        action = input(
            "Choose function (0 exit, 1 ICAO, 2 runways, 3 arrivals): "
        ).strip()
        try:
            if action == "0":
                print("Exiting...")
                return
            if action == "1":
                print(get_icao(airport))
            elif action == "2":
                data = get_runway_data(airport)
                print(
                    f"{data['name']} ({data['icao']}) — "
                    f"METAR: {data['metar'] or 'unavailable'}"
                )
                for end in data["runway_ends"]:
                    print(
                        f"Runway {end['runway']}: heading {end['heading_deg']}°, "
                        f"headwind {end['headwind_kt']} kt, crosswind {end['crosswind_kt']} kt"
                    )
            elif action == "3":
                for flight in get_arrivals(airport):
                    print(flight)
            else:
                print("No command found.")
        except (AirportDataError, ValueError) as error:
            print(f"Could not retrieve airport data: {error}")
