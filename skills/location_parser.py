"""Reusable skill: parse and normalize location strings."""

import re
from typing import Optional, Tuple


def normalize_city(query: str) -> str:
    """Strip extra whitespace and title-case a city name."""
    return re.sub(r"\s+", " ", query.strip()).title()


def extract_country_code(query: str) -> Tuple[str, Optional[str]]:
    """
    Split 'City, CC' into ('City', 'CC').
    Returns (city, None) if no country code found.
    """
    parts = [p.strip() for p in query.split(",")]
    if len(parts) == 2 and len(parts[1]) == 2:
        return parts[0], parts[1].upper()
    return query, None


def build_owm_query(city: str, country_code: Optional[str] = None) -> str:
    """Build an OpenWeatherMap-compatible city query string."""
    if country_code:
        return f"{city},{country_code}"
    return city


def is_coordinate_pair(query: str) -> Optional[Tuple[float, float]]:
    """Return (lat, lon) if the query looks like '40.7,-74.0', else None."""
    match = re.match(r"^(-?\d+\.?\d*)\s*,\s*(-?\d+\.?\d*)$", query.strip())
    if match:
        return float(match.group(1)), float(match.group(2))
    return None
