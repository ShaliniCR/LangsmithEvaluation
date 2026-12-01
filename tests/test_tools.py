import json

from restaurant_agent.data import ALL_NAMES, DETAILS
from restaurant_agent.tools import (
    TOOL_NAMES,
    check_reservation_availability,
    get_restaurant_details,
    search_restaurants_by_cuisine,
)


def call(tool, **args):
    return json.loads(tool.invoke(args))


def test_world_has_12_restaurants_and_7_detail_records():
    assert len(ALL_NAMES) == 12 and len(set(ALL_NAMES)) == 12
    assert len(DETAILS) == 7 and set(DETAILS) <= set(ALL_NAMES)


def test_tool_names_match_the_reference_deck():
    assert TOOL_NAMES == ["search_restaurants_by_cuisine", "get_restaurant_details",
                          "check_reservation_availability"]


def test_search_is_case_insensitive_and_lists_three():
    out = call(search_restaurants_by_cuisine, cuisine="  ITALIAN ")
    assert [r["name"] for r in out["restaurants"]] == ["Pasta Dreams", "Pizza Bella", "Roma Kitchen"]


def test_search_unsupported_cuisine_returns_error_with_supported_list():
    out = call(search_restaurants_by_cuisine, cuisine="Thai")
    assert "error" in out and "Mexican" in out["supported"]


def test_details_found_missing_and_unknown():
    assert call(get_restaurant_details, restaurant_name="curry house")["phone"] == "9333444555"
    assert "No details" in call(get_restaurant_details, restaurant_name="Pasta Dreams")["error"]
    assert "not found" in call(get_restaurant_details, restaurant_name="Royal Feast")["error"]


def test_details_have_no_menu_prices():
    assert all("price" not in d and "menu" not in d for d in DETAILS.values())


def test_availability_free_booked_and_validation():
    free = call(check_reservation_availability, restaurant_name="Spice Palace", date="2024-11-15", party_size=4)
    assert free["available"] is True and free["fully_booked"] is False
    full = call(check_reservation_availability, restaurant_name="Pizza Bella", date="2024-11-15", party_size=2)
    assert full["available"] is False and full["fully_booked"] is True
    tight = call(check_reservation_availability, restaurant_name="Curry House", date="2024-11-16", party_size=5)
    assert tight["available"] is False and tight["fully_booked"] is False
    assert "Invalid date" in call(check_reservation_availability, restaurant_name="Taj Flavors",
                                  date="November 16, 2024", party_size=6)["error"]
    assert "party_size" in call(check_reservation_availability, restaurant_name="Taj Flavors",
                                date="2024-11-16", party_size=0)["error"]
