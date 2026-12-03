"""Integration layer: every call to an outside service happens here, on the server.
The browser never sees an API key.

Errors are converted into ServiceError with a friendly message. We deliberately
don't pass along the original exception text, because it can contain the request
URL (which includes the API key).
"""
from datetime import datetime, timedelta, timezone

import requests

import config

WEATHER_URL = "https://api.openweathermap.org/data/2.5/forecast"


class ServiceError(Exception):
    """A friendly, safe-to-show message about an outside service problem."""


class LocationNotFound(ServiceError):
    """The weather service doesn't recognize the location."""


# ---------- Weather (OpenWeatherMap) ----------
def _fetch_forecast(location):
    """Call the forecast API for a location and return the parsed JSON."""
    if not config.WEATHER_API_KEY:
        raise ServiceError("Weather isn't set up yet. Add WEATHER_API_KEY to your .env file.")
    if not location:
        raise ServiceError("Set your camp location on the Settings page first.")

    try:
        response = requests.get(
            WEATHER_URL,
            params={
                "q": location,
                "appid": config.WEATHER_API_KEY,
                "units": "imperial",
            },
            timeout=10,
        )
    except requests.exceptions.RequestException:
        raise ServiceError(
            "Couldn't reach the weather service. Please try again in a moment."
        ) from None

    if response.status_code == 401:
        raise ServiceError(
            "The weather key was rejected. New keys can take a while to activate."
        )
    if response.status_code == 404:
        raise LocationNotFound(
            "We couldn't find that location. Try City,StateCode,US, like Auburn,AL,US."
        )
    if response.status_code != 200:
        raise ServiceError("The weather service had a problem. Please try again later.")

    try:
        return response.json()
    except ValueError:
        raise ServiceError("The weather service sent an unreadable response.") from None


def check_location(location):
    """Confirm the weather service recognizes a location. Returns the city it found."""
    data = _fetch_forecast(location)
    try:
        return f"{data['city']['name']}, {data['city']['country']}"
    except (KeyError, TypeError):
        return location


def get_forecast(location, activity_date, start_time, end_time):
    """Fetch the 5-day forecast and summarize it for one activity's time window."""
    data = _fetch_forecast(location)
    return _summarize_forecast(data, activity_date, start_time, end_time)


def _summarize_forecast(data, activity_date, start_time, end_time):
    """Pick the 3-hour forecast blocks that overlap the activity and summarize them."""
    try:
        utc_offset = data.get("city", {}).get("timezone", 0)  # seconds from UTC
        start = datetime.strptime(f"{activity_date} {start_time}", "%Y-%m-%d %H:%M")
        end = datetime.strptime(f"{activity_date} {end_time}", "%Y-%m-%d %H:%M")

        same_day, overlapping = [], []
        for block in data["list"]:
            # Convert the block's UTC timestamp to the camp's local wall-clock time.
            local = datetime.fromtimestamp(
                block["dt"] + utc_offset, tz=timezone.utc
            ).replace(tzinfo=None)
            if local.strftime("%Y-%m-%d") != activity_date:
                continue
            same_day.append(block)
            if local < end and start < local + timedelta(hours=3):
                overlapping.append(block)

        chosen = overlapping or same_day
        if not chosen:
            raise ServiceError(
                "No forecast is available for that time yet. "
                "The service only covers the next 5 days."
            )

        return {
            "description": chosen[0]["weather"][0]["description"].capitalize(),
            "temp_f": round(max(b["main"]["temp"] for b in chosen)),
            "rain_chance": round(max(b.get("pop", 0) for b in chosen) * 100),
            "wind_mph": round(max(b["wind"]["speed"] for b in chosen)),
        }
    except (KeyError, IndexError, TypeError, ValueError):
        raise ServiceError("The weather service sent data we couldn't read.") from None