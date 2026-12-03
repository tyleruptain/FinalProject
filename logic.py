"""Business logic: validation, calculations, and decisions.

Kept separate from the routes so each piece is easy to test and explain.
"""
import re
from datetime import date, datetime

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
EXPENSE_CATEGORIES = ["Supplies", "Venue", "Food", "Staff", "Transportation", "Other"]


def _parse_date(text):
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def _parse_time(text):
    try:
        return datetime.strptime(text, "%H:%M")
    except ValueError:
        return None


# ---------- Campers ----------
def validate_camper(form):
    """Check submitted camper data. Returns (clean_data, errors)."""
    errors = []

    name = form.get("name", "").strip()
    if not name:
        errors.append("Camper name is required.")
    elif len(name) > 80:
        errors.append("Camper name is too long.")

    age = None
    try:
        age = int(form.get("age", "").strip())
        if not 5 <= age <= 18:
            errors.append("Age must be between 5 and 18.")
    except ValueError:
        errors.append("Age must be a whole number.")

    email = form.get("guardian_email", "").strip()
    if not EMAIL_PATTERN.match(email):
        errors.append("Please enter a valid guardian email address.")

    fee = None
    try:
        fee = float(form.get("fee", "").strip())
        if not 0 <= fee <= 5000:
            errors.append("Fee must be between $0 and $5,000.")
    except ValueError:
        errors.append("Fee must be a number.")

    clean = {"name": name, "age": age, "guardian_email": email, "fee": fee}
    return clean, errors


# ---------- Activities ----------
def validate_activity(form):
    """Check submitted activity data. Returns (clean_data, errors)."""
    errors = []

    name = form.get("name", "").strip()
    location = form.get("location", "").strip()
    date_text = form.get("date", "").strip()
    start_text = form.get("start_time", "").strip()
    end_text = form.get("end_time", "").strip()

    if not name:
        errors.append("Activity name is required.")
    elif len(name) > 80:
        errors.append("Activity name is too long.")

    if not location:
        errors.append("Location is required.")
    elif len(location) > 60:
        errors.append("Location name is too long.")

    if _parse_date(date_text) is None:
        errors.append("Please enter a valid date.")

    start = _parse_time(start_text)
    end = _parse_time(end_text)
    if start is None or end is None:
        errors.append("Please enter a valid start and end time.")
    elif end <= start:
        errors.append("End time must be after the start time.")

    clean = {
        "name": name,
        "date": date_text,
        "start_time": start_text,
        "end_time": end_text,
        "location": location,
        "is_outdoor": 1 if form.get("is_outdoor") else 0,
    }
    return clean, errors


def find_conflicts(new_activity, existing_activities):
    """Return existing activities that use the same place at an overlapping time.

    Two time ranges overlap when each one starts before the other ends.
    Back-to-back activities (one ends exactly when the next starts) are fine.
    "HH:MM" strings compare correctly as text, so no conversion is needed.
    """
    conflicts = []
    for other in existing_activities:
        same_day = other["date"] == new_activity["date"]
        same_place = other["location"].lower() == new_activity["location"].lower()
        overlaps = (
            new_activity["start_time"] < other["end_time"]
            and other["start_time"] < new_activity["end_time"]
        )
        if same_day and same_place and overlaps:
            conflicts.append(other)
    return conflicts


def upcoming_activities(activities, limit=5):
    """Return the next few activities from today onward."""
    today = date.today().isoformat()
    future = [a for a in activities if a["date"] >= today]
    return future[:limit]


# ---------- Expenses and finances ----------
def validate_expense(form):
    """Check submitted expense data. Returns (clean_data, errors)."""
    errors = []

    description = form.get("description", "").strip()
    category = form.get("category", "").strip()
    date_text = form.get("date", "").strip()

    if not description:
        errors.append("Expense description is required.")
    elif len(description) > 100:
        errors.append("Expense description is too long.")

    if category not in EXPENSE_CATEGORIES:
        errors.append("Please choose a valid category.")

    amount = None
    try:
        amount = float(form.get("amount", "").strip())
        if not 0 < amount <= 100000:
            errors.append("Amount must be greater than $0 and at most $100,000.")
    except ValueError:
        errors.append("Amount must be a number.")

    if _parse_date(date_text) is None:
        errors.append("Please enter a valid date.")

    clean = {
        "description": description,
        "category": category,
        "amount": amount,
        "date": date_text,
    }
    return clean, errors


def calculate_finances(campers, expenses):
    """Turn raw camper and expense rows into the numbers the director needs."""
    collected = sum(c["fee"] for c in campers if c["paid"])
    pending = sum(c["fee"] for c in campers if not c["paid"])
    total_expenses = sum(e["amount"] for e in expenses)
    projected_revenue = collected + pending

    return {
        "collected": round(collected, 2),
        "pending": round(pending, 2),
        "total_expenses": round(total_expenses, 2),
        "projected_profit": round(projected_revenue - total_expenses, 2),
    }


def expenses_by_category(expenses):
    """Total spending per category, largest first, with each share of the whole."""
    totals = {}
    for e in expenses:
        totals[e["category"]] = totals.get(e["category"], 0) + e["amount"]

    grand_total = sum(totals.values())
    rows = []
    for category, amount in sorted(totals.items(), key=lambda item: -item[1]):
        percent = round(amount / grand_total * 100) if grand_total else 0
        rows.append({"category": category, "amount": round(amount, 2), "percent": percent})
    return rows

# ---------- Weather decisions ----------
def assess_weather_risk(forecast):
    """Turn raw forecast numbers into a plain-English decision for the director."""
    rain = forecast["rain_chance"]
    wind = forecast["wind_mph"]
    temp = forecast["temp_f"]

    risks = []
    if rain >= 60:
        risks.append("a high chance of rain")
    if wind >= 25:
        risks.append("strong winds")
    if temp >= 95:
        risks.append("extreme heat")
    if risks:
        return {
            "level": "risky",
            "advice": "Expect " + " and ".join(risks)
            + ". Consider an indoor backup or rescheduling.",
        }

    cautions = []
    if rain >= 30:
        cautions.append("possible rain")
    if wind >= 18:
        cautions.append("breezy conditions")
    if temp >= 88:
        cautions.append("hot weather")
    if cautions:
        return {
            "level": "watch",
            "advice": "Keep an eye on " + " and ".join(cautions)
            + ". Have a backup plan ready.",
        }

    return {"level": "ok", "advice": "Good conditions for an outdoor activity."}


# ---------- Weather decisions ----------
def assess_weather_risk(forecast):
    """Turn raw forecast numbers into a plain-English decision for the director."""
    rain = forecast["rain_chance"]
    wind = forecast["wind_mph"]
    temp = forecast["temp_f"]

    risks = []
    if rain >= 60:
        risks.append("a high chance of rain")
    if wind >= 25:
        risks.append("strong winds")
    if temp >= 95:
        risks.append("extreme heat")
    if risks:
        return {
            "level": "risky",
            "advice": "Expect " + " and ".join(risks)
            + ". Consider an indoor backup or rescheduling.",
        }

    cautions = []
    if rain >= 30:
        cautions.append("possible rain")
    if wind >= 18:
        cautions.append("breezy conditions")
    if temp >= 88:
        cautions.append("hot weather")
    if cautions:
        return {
            "level": "watch",
            "advice": "Keep an eye on " + " and ".join(cautions)
            + ". Have a backup plan ready.",
        }

    return {"level": "ok", "advice": "Good conditions for an outdoor activity."}


# ---------- Weather decisions ----------
def assess_weather_risk(forecast):
    """Turn raw forecast numbers into a plain-English decision for the director."""
    rain = forecast["rain_chance"]
    wind = forecast["wind_mph"]
    temp = forecast["temp_f"]

    risks = []
    if rain >= 60:
        risks.append("a high chance of rain")
    if wind >= 25:
        risks.append("strong winds")
    if temp >= 95:
        risks.append("extreme heat")
    if risks:
        return {
            "level": "risky",
            "advice": "Expect " + " and ".join(risks)
            + ". Consider an indoor backup or rescheduling.",
        }

    cautions = []
    if rain >= 30:
        cautions.append("possible rain")
    if wind >= 18:
        cautions.append("breezy conditions")
    if temp >= 88:
        cautions.append("hot weather")
    if cautions:
        return {
            "level": "watch",
            "advice": "Keep an eye on " + " and ".join(cautions)
            + ". Have a backup plan ready.",
        }

    return {"level": "ok", "advice": "Good conditions for an outdoor activity."}


def format_weather_note(forecast, risk):
    """One-line summary that gets saved with the activity."""
    return (
        f"{forecast['description']}, {forecast['temp_f']}F, "
        f"{forecast['rain_chance']}% chance of rain, wind {forecast['wind_mph']} mph. "
        f"{risk['level'].capitalize()}: {risk['advice']}"
    )

def template_parent_notice(activity):
    """Build a parent notice in plain Python. The wording depends on the weather risk."""
    note = activity["weather_note"] or ""

    if note.startswith("Risky:") or "Risky:" in note:
        plan = (
            "Because of the forecast, we may move this activity indoors or reschedule it. "
            "We will confirm the final plan as soon as possible."
        )
    elif "Watch:" in note:
        plan = "We are keeping an eye on the weather and have a backup plan ready."
    else:
        plan = "We plan to go ahead as scheduled."

    forecast_line = f" Forecast: {note.split('. ')[0]}." if note else ""

    return (
        "Hello families,\n\n"
        f"Here is an update about {activity['name']} on {activity['date']} "
        f"from {activity['start_time']} to {activity['end_time']} at {activity['location']}."
        f"{forecast_line} {plan} "
        "Please send campers with water, sun protection, and rain gear if needed.\n\n"
        "Thank you,\nThe Camp Team"
    )

# ---------- Camp location ----------
LOCATION_PATTERN = re.compile(r"^[\w .,'\-]+$")


def validate_location(form):
    """Check the submitted camp location. Returns (location, errors)."""
    raw = form.get("location", "").strip()
    errors = []

    if not raw:
        errors.append("Please enter a camp location.")
    elif len(raw) > 80:
        errors.append("Location is too long.")
    elif not LOCATION_PATTERN.match(raw):
        errors.append(
            "Use only letters, numbers, spaces, commas, periods, hyphens, and apostrophes."
        )

    # "Auburn, AL, US" -> "Auburn,AL,US", the format the weather service expects.
    location = re.sub(r"\s*,\s*", ",", raw)
    return location, errors