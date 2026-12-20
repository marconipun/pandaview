"""Demo accounts, one per role. Used by the seed script and the login page's demo buttons."""

from app.models import Role

DEMO_PASSWORD = "demo1234"

DEMO_USERS = [
    {"email": "manager@pandaview.demo", "name": "Maya Manager", "role": Role.manager, "phone": "07700 900001"},
    {"email": "landlord@pandaview.demo", "name": "Leo Landlord", "role": Role.landlord, "phone": "07700 900002"},
    {
        "email": "plumber@pandaview.demo",
        "name": "Pat Plumber",
        "role": Role.trade,
        "phone": "07700 900003",
        "trade_type": "plumbing",
    },
    {
        "email": "electrician@pandaview.demo",
        "name": "Eve Electrician",
        "role": Role.trade,
        "phone": "07700 900004",
        "trade_type": "electrical",
    },
]


# Sample properties for the demo manager. The first is linked to the demo landlord.
DEMO_PROPERTIES = [
    {
        "name": "Flat 4, Riverside Court",
        "address": "12 Riverside Court, Leeds LS1 4AB",
        "landlord_email": "landlord@pandaview.demo",
        "rooms": [
            ("Hallway", "hallway"),
            ("Living room", "living"),
            ("Kitchen", "kitchen"),
            ("Bathroom", "bathroom"),
            ("Bedroom 1", "bedroom"),
            ("Bedroom 2", "bedroom"),
        ],
        "inspections": [("check_in", "completed")],
    },
    {
        "name": "27 Oak Lane",
        "address": "27 Oak Lane, Harrogate HG2 0PL",
        "landlord_email": None,
        "rooms": [
            ("Hallway", "hallway"),
            ("Living room", "living"),
            ("Kitchen", "kitchen"),
            ("Dining room", "dining"),
            ("Bathroom", "bathroom"),
            ("Main bedroom", "bedroom"),
            ("Garden", "exterior"),
        ],
        "inspections": [],
    },
]
