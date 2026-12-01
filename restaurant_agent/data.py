"""The agent's whole world: 12 restaurants, details for only 7 of them, and a booking book.

The details gap is deliberate (as in the reference deck): it produces a realistic
"tool says not found" path that the trace view and the graders must handle.
"""

from __future__ import annotations

# cuisine -> list of (name, rating, price level)
RESTAURANTS: dict[str, list[dict]] = {
    "indian": [
        {"name": "Spice Palace", "rating": 4.5, "price": "₹₹"},
        {"name": "Curry House", "rating": 4.3, "price": "₹"},
        {"name": "Taj Flavors", "rating": 4.1, "price": "₹₹₹"},
    ],
    "italian": [
        {"name": "Pasta Dreams", "rating": 4.6, "price": "₹₹₹"},
        {"name": "Pizza Bella", "rating": 4.4, "price": "₹₹"},
        {"name": "Roma Kitchen", "rating": 4.2, "price": "₹₹"},
    ],
    "chinese": [
        {"name": "Dragon Wok", "rating": 4.4, "price": "₹₹"},
        {"name": "Golden Panda", "rating": 4.0, "price": "₹"},
        {"name": "Szechuan House", "rating": 4.2, "price": "₹₹"},
    ],
    "mexican": [
        {"name": "Taco Fiesta", "rating": 4.3, "price": "₹"},
        {"name": "El Sombrero", "rating": 4.1, "price": "₹₹"},
        {"name": "Casa Verde", "rating": 3.9, "price": "₹₹"},
    ],
}

# Only 7 of the 12 have a details record.
DETAILS: dict[str, dict] = {
    "Spice Palace": {
        "cuisine": "Indian", "rating": 4.5, "address": "12 MG Road, Central",
        "phone": "9111222333", "hours": "12 PM - 11 PM",
        "speciality": "Butter Chicken, Garlic Naan",
    },
    "Curry House": {
        "cuisine": "Indian", "rating": 4.3, "address": "555 Flavor Street, Old Town",
        "phone": "9333444555", "hours": "11 AM - 10 PM",
        "speciality": "Paneer Tikka, Dal Makhani",
    },
    "Taj Flavors": {
        "cuisine": "Indian", "rating": 4.1, "address": "8 Lake View Lane, Riverside",
        "phone": "9444555666", "hours": "1 PM - 11 PM",
        "speciality": "Hyderabadi Biryani",
    },
    "Pizza Bella": {
        "cuisine": "Italian", "rating": 4.4, "address": "21 Market Square, Uptown",
        "phone": "9555666777", "hours": "11 AM - 11 PM",
        "speciality": "Wood-fired Margherita",
    },
    "Roma Kitchen": {
        "cuisine": "Italian", "rating": 4.2, "address": "3 Hill Road, Westend",
        "phone": "9666777888", "hours": "12 PM - 10 PM",
        "speciality": "Lasagna, Tiramisu",
    },
    "Dragon Wok": {
        "cuisine": "Chinese", "rating": 4.4, "address": "77 Silk Street, Eastgate",
        "phone": "9777888999", "hours": "12 PM - 11 PM",
        "speciality": "Hakka Noodles, Dim Sum",
    },
    "Taco Fiesta": {
        "cuisine": "Mexican", "rating": 4.3, "address": "40 Sunset Avenue, Southside",
        "phone": "9888999000", "hours": "11 AM - 12 AM",
        "speciality": "Birria Tacos",
    },
}

# (restaurant, date) -> seats already taken. Capacity is fixed per restaurant.
CAPACITY = 20
BOOKED_SEATS: dict[tuple[str, str], int] = {
    ("Pizza Bella", "2024-11-15"): 20,   # fully booked
    ("Spice Palace", "2024-12-25"): 20,  # fully booked on Christmas
    ("Curry House", "2024-11-16"): 16,
    ("Taj Flavors", "2024-11-16"): 10,
}

ALL_NAMES = [r["name"] for rows in RESTAURANTS.values() for r in rows]
