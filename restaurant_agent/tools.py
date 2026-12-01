"""The three tools the agent can call. Pure, deterministic functions so tests and
graders can rely on exact outputs."""

from __future__ import annotations

import json
import re

from langchain_core.tools import tool

from .data import ALL_NAMES, BOOKED_SEATS, CAPACITY, DETAILS, RESTAURANTS

_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _canonical(name: str) -> str | None:
    """Case/space-insensitive lookup of a restaurant name."""
    key = " ".join(name.lower().split())
    for n in ALL_NAMES:
        if n.lower() == key:
            return n
    return None


@tool
def search_restaurants_by_cuisine(cuisine: str) -> str:
    """Find restaurants for a cuisine. Supported cuisines: Indian, Italian, Chinese, Mexican."""
    rows = RESTAURANTS.get(cuisine.strip().lower())
    if rows is None:
        return json.dumps({
            "error": f"Unsupported cuisine '{cuisine}'.",
            "supported": ["Indian", "Italian", "Chinese", "Mexican"],
        })
    return json.dumps({"cuisine": cuisine.strip().title(), "restaurants": rows}, ensure_ascii=False)


@tool
def get_restaurant_details(restaurant_name: str) -> str:
    """Get address, phone, opening hours and speciality of one restaurant."""
    name = _canonical(restaurant_name)
    if name is None:
        return json.dumps({"error": f"Restaurant '{restaurant_name}' not found."})
    details = DETAILS.get(name)
    if details is None:
        return json.dumps({"error": f"No details available for '{name}'."})
    return json.dumps(details, ensure_ascii=False)


@tool
def check_reservation_availability(restaurant_name: str, date: str, party_size: int) -> str:
    """Check whether a table is free. `date` must be YYYY-MM-DD. This only checks; it never books."""
    name = _canonical(restaurant_name)
    if name is None:
        return json.dumps({"error": f"Restaurant '{restaurant_name}' not found."})
    if not _DATE.match(date):
        return json.dumps({"error": f"Invalid date '{date}'. Use YYYY-MM-DD."})
    if party_size < 1:
        return json.dumps({"error": "party_size must be at least 1."})
    free = CAPACITY - BOOKED_SEATS.get((name, date), 0)
    return json.dumps({
        "restaurant": name, "date": date, "party_size": party_size,
        "available": free >= party_size,
        "fully_booked": free == 0,
    })


ALL_TOOLS = [search_restaurants_by_cuisine, get_restaurant_details, check_reservation_availability]
TOOL_NAMES = [t.name for t in ALL_TOOLS]
