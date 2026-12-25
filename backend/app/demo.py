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
    {"email": "cto@pandaview.demo", "name": "Cleo CTO", "role": Role.cto, "phone": "07700 900005"},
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
        # Evidence for the completed check-in: (file in app/demo_assets, room name or None = not sorted yet).
        "evidence": [
            ("flat-walkthrough.mp4", None),
            ("flat-living-room.jpg", "Living room"),
            ("flat-kitchen.jpg", "Kitchen"),
            ("flat-bedroom-1.jpg", "Bedroom 1"),
        ],
        # (file in app/demo_assets, room name or None for the whole property); the first is the cover.
        "photos": [
            ("flat-exterior.jpg", None),
            ("flat-living-room.jpg", "Living room"),
            ("flat-kitchen.jpg", "Kitchen"),
            ("flat-bedroom-1.jpg", "Bedroom 1"),
            ("flat-bedroom-2.jpg", "Bedroom 2"),
        ],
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
        "photos": [
            ("house-exterior.jpg", None),
            ("house-garden.jpg", "Garden"),
            ("house-kitchen.jpg", "Kitchen"),
            ("house-living-room.jpg", "Living room"),
            ("house-bedroom.jpg", "Main bedroom"),
        ],
    },
]
