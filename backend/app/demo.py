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
