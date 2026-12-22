import pandas as pd
import streamlit as st

from airport_logic import normalize_icao
from services import AirportDataError, get_arrivals, get_runway_data

st.set_page_config(page_title="SkyScraper", layout="wide")
st.title("SkyScraper")
st.caption("A local prototype for exploring airport runway and arrival data.")
st.info(
    "Wind-favored runway ends are not necessarily the runways currently in use. "
    "This prototype does not yet identify public, safe plane-spotting locations."
)

with st.form("airport-search"):
    icao = st.text_input("Airport ICAO code", value="KJFK", max_chars=4).strip().upper()
    submitted = st.form_submit_button("Load airport data", type="primary")

if submitted:
    st.session_state.pop("airport_data", None)
    st.session_state.pop("arrivals", None)
    st.session_state.pop("airport_errors", None)
    try:
        icao = normalize_icao(icao)
    except ValueError as error:
        st.error(str(error))
    else:
        errors = []

        with st.spinner(f"Loading data for {icao}..."):
            try:
                st.session_state["airport_data"] = get_runway_data(icao)
            except (AirportDataError, ValueError) as error:
                errors.append(f"Runway data: {error}")
            try:
                st.session_state["arrivals"] = get_arrivals(icao)
            except (AirportDataError, ValueError) as error:
                errors.append(f"Arrivals: {error}")
        st.session_state["airport_errors"] = errors

if st.session_state.get("airport_errors"):
    for error in st.session_state["airport_errors"]:
        st.error(error)

airport_data = st.session_state.get("airport_data")
if airport_data:
    st.subheader(f"{airport_data['name']} ({airport_data['icao']})")
    wind_direction = airport_data["wind_direction"]
    wind_speed = airport_data["wind_speed"]
    wind_direction_display = (
        f"{wind_direction}°"
        if isinstance(wind_direction, (int, float))
        else wind_direction
    )
    wind = (
        f"{wind_direction_display} at {wind_speed} kt"
        if wind_direction is not None and wind_speed is not None
        else "unavailable"
    )
    st.metric("Reported wind", wind)
    st.caption(f"METAR: {airport_data['metar'] or 'Unavailable'}")

    st.markdown("#### Runway-end wind alignment")
    runway_rows = [
        {
            "Runway end": f"{end['runway']}",
            "Heading": f"{end['heading_deg']}°",
            "Headwind (kt)": end["headwind_kt"],
            "Crosswind (kt)": end["crosswind_kt"],
            "Latitude": round(end["latitude"], 5),
            "Longitude": round(end["longitude"], 5),
        }
        for end in airport_data["runway_ends"]
    ]
    st.dataframe(
        pd.DataFrame(runway_rows), hide_index=True, width="stretch"
    )
    st.caption(
        "Positive headwind is favorable; negative values indicate tailwind. "
        "Threshold coordinates are approximate and are not observer locations."
    )
    map_data = pd.DataFrame(
        [
            {"latitude": end["latitude"], "longitude": end["longitude"]}
            for end in airport_data["runway_ends"]
        ]
    )
    st.map(map_data, zoom=11)

arrivals = st.session_state.get("arrivals")
if arrivals is not None:
    st.markdown("#### FlightAware inbound / scheduled flights")
    if arrivals:
        st.dataframe(pd.DataFrame(arrivals), hide_index=True, width="stretch")
    else:
        st.info("No inbound flights were listed by FlightAware for this airport.")
