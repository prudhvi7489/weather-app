"""Reusable skill: unit conversion for weather data."""


def celsius_to_fahrenheit(c: float) -> float:
    return c * 9 / 5 + 32


def fahrenheit_to_celsius(f: float) -> float:
    return (f - 32) * 5 / 9


def mps_to_kmh(mps: float) -> float:
    return mps * 3.6


def mps_to_mph(mps: float) -> float:
    return mps * 2.237


def hpa_to_inhg(hpa: float) -> float:
    return hpa * 0.02953


def meters_to_miles(m: float) -> float:
    return m / 1609.34


def wind_direction_label(degrees: float) -> str:
    dirs = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
            "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
    idx = round(degrees / 22.5) % 16
    return dirs[idx]


def uv_index_label(uvi: float) -> str:
    if uvi < 3:
        return "Low"
    if uvi < 6:
        return "Moderate"
    if uvi < 8:
        return "High"
    if uvi < 11:
        return "Very High"
    return "Extreme"
