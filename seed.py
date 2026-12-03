"""Fills the database with fictional camp data for development and the demo.
Run once: python seed.py  (delete campflow.db first to reseed)."""
from datetime import date, timedelta

import database


def seed():
    database.init_db()
    if database.get_campers():
        print("Database already has data. Delete campflow.db to reseed.")
        return

    names = [
        "Ava Thompson", "Liam Carter", "Maya Patel", "Noah Rivera",
        "Emma Brooks", "Ethan Kim", "Sofia Alvarez", "Jackson Reed",
        "Olivia Nguyen", "Lucas Bennett", "Chloe Martin", "Mason Hughes",
        "Zoe Campbell", "Caleb Foster", "Lily Sanders", "Owen Price",
    ]
    for i, name in enumerate(names):
        camper_id = database.add_camper(
            name, 8 + (i % 9), f"parent{i + 1}@example.com", 275.0
        )
        if i < 11:  # most families have already paid
            database.mark_camper_paid(camper_id)

    today = date.today()
    activities = [
        ("Warm-up Games", 0, "09:00", "10:00", "Main Field", 1),
        ("Script Read-through", 0, "10:30", "12:00", "Main Stage", 0),
        ("Set Building", 1, "09:00", "11:30", "Workshop", 0),
        ("Scavenger Hunt", 2, "13:00", "15:00", "Main Field", 1),
        ("Scene Rehearsal", 2, "09:30", "11:30", "Main Stage", 0),
        ("Dress Rehearsal", 3, "10:00", "13:00", "Main Stage", 0),
        ("Talent Show Picnic", 4, "12:00", "14:00", "Lakeside Lawn", 1),
    ]
    for name, offset, start, end, location, outdoor in activities:
        day = (today + timedelta(days=offset)).isoformat()
        database.add_activity(name, day, start, end, location, outdoor)

    expenses = [
        ("Script licensing", "Supplies", 320.00, 0),
        ("Fabric and costume supplies", "Supplies", 185.50, 1),
        ("Venue rental", "Venue", 600.00, 2),
        ("Snacks and water", "Food", 140.25, 3),
        ("Counselor stipends", "Staff", 900.00, 4),
    ]
    for description, category, amount, days_ago in expenses:
        day = (today - timedelta(days=days_ago)).isoformat()
        database.add_expense(description, category, amount, day)

    print("Seeded fictional camp data.")


if __name__ == "__main__":
    seed()