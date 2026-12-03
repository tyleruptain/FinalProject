"""Application tier: Flask routes. Each route collects data, calls the
business logic, and renders a template."""
from datetime import date

from flask import Flask, render_template, request, redirect, url_for, flash, jsonify

import config
import database
import logic
import services

app = Flask(__name__)
app.secret_key = config.SECRET_KEY  # needed for flash messages

database.init_db()

def current_location():
    """The saved camp location, or the optional default from .env."""
    return database.get_setting("camp_location") or config.CAMP_LOCATION


def save_location(new_location, old_location):
    """Store the location. Old forecasts no longer apply if the place changed."""
    if new_location != old_location:
        database.clear_weather_notes()
    database.set_setting("camp_location", new_location)

@app.template_filter("money")
def money(value):
    return f"${value:,.2f}"


@app.route("/")
def dashboard():
    campers_list = database.get_campers()
    expenses = database.get_expenses()
    activities = database.get_activities()

    return render_template(
        "dashboard.html",
        camper_count=len(campers_list),
        finances=logic.calculate_finances(campers_list, expenses),
        upcoming=logic.upcoming_activities(activities),
    )


@app.route("/campers", methods=["GET", "POST"])
def campers():
    form_data = {}

    if request.method == "POST":
        form_data = request.form
        clean, errors = logic.validate_camper(request.form)

        if errors:
            for error in errors:
                flash(error, "error")
        else:
            database.add_camper(
                clean["name"], clean["age"], clean["guardian_email"], clean["fee"]
            )
            flash(f"{clean['name']} was registered.", "success")
            return redirect(url_for("campers"))

    return render_template(
        "campers.html", campers=database.get_campers(), form_data=form_data
    )


@app.route("/campers/<int:camper_id>/paid", methods=["POST"])
def camper_paid(camper_id):
    database.mark_camper_paid(camper_id)
    flash("Payment recorded.", "success")
    return redirect(url_for("campers"))


@app.route("/schedule", methods=["GET", "POST"])
def schedule():
    form_data = {}
    activities = database.get_activities()

    if request.method == "POST":
        form_data = request.form
        clean, errors = logic.validate_activity(request.form)

        # Only check for conflicts once the input itself is valid.
        if not errors:
            for c in logic.find_conflicts(clean, activities):
                errors.append(
                    f"Conflict: {c['name']} already uses {c['location']} "
                    f"from {c['start_time']} to {c['end_time']} on {c['date']}."
                )

        if errors:
            for error in errors:
                flash(error, "error")
        else:
            database.add_activity(
                clean["name"], clean["date"], clean["start_time"],
                clean["end_time"], clean["location"], clean["is_outdoor"],
            )
            flash(f"{clean['name']} was added to the schedule.", "success")
            return redirect(url_for("schedule"))

    locations = sorted({a["location"] for a in activities})
    return render_template(
        "schedule.html",
        activities=activities,
        form_data=form_data,
        locations=locations,
        today=date.today().isoformat(),
        location=current_location(),
    )


@app.route("/budget", methods=["GET", "POST"])
def budget():
    form_data = {}

    if request.method == "POST":
        form_data = request.form
        clean, errors = logic.validate_expense(request.form)

        if errors:
            for error in errors:
                flash(error, "error")
        else:
            database.add_expense(
                clean["description"], clean["category"], clean["amount"], clean["date"]
            )
            flash("Expense logged.", "success")
            return redirect(url_for("budget"))

    campers_list = database.get_campers()
    expenses = database.get_expenses()
    return render_template(
        "budget.html",
        finances=logic.calculate_finances(campers_list, expenses),
        breakdown=logic.expenses_by_category(expenses),
        expenses=expenses,
        categories=logic.EXPENSE_CATEGORIES,
        form_data=form_data,
        today=date.today().isoformat(),
    )


@app.route("/api/weather/<int:activity_id>")
def api_weather(activity_id):
    """Called by JavaScript. Flask talks to the weather service and returns JSON."""
    activity = database.get_activity(activity_id)
    if activity is None:
        return jsonify({"error": "Activity not found."}), 404
    if not activity["is_outdoor"]:
        return jsonify({"error": "Weather checks are only for outdoor activities."}), 400

    try:
        forecast = services.get_forecast(
            current_location(),
            activity["date"], activity["start_time"], activity["end_time"],
        )
    except services.ServiceError as error:
        return jsonify({"error": str(error)}), 502

    risk = logic.assess_weather_risk(forecast)
    note = logic.format_weather_note(forecast, risk)
    database.update_weather_note(activity_id, note)  # saved so it persists
    return jsonify({"note": note, "forecast": forecast, "risk": risk})


@app.route("/api/notice/<int:activity_id>", methods=["POST"])
def api_notice(activity_id):
    """Builds a parent notice from the activity and its saved weather note."""
    activity = database.get_activity(activity_id)
    if activity is None:
        return jsonify({"error": "Activity not found."}), 404

    return jsonify({"notice": logic.template_parent_notice(activity)})

@app.route("/settings", methods=["GET", "POST"])
def settings():
    form_data = {}

    if request.method == "POST":
        form_data = request.form
        location, errors = logic.validate_location(request.form)

        if errors:
            for error in errors:
                flash(error, "error")
        else:
            old_location = current_location()
            try:
                found = services.check_location(location)
            except services.LocationNotFound as error:
                flash(str(error), "error")  # don't save a place that doesn't exist
            except services.ServiceError:
                # Weather service is down or not configured: save it, but say so.
                save_location(location, old_location)
                flash("Location saved, but we couldn't verify it with the weather service right now.", "success")
                return redirect(url_for("settings"))
            else:
                save_location(location, old_location)
                flash(f"Camp location set to {found}.", "success")
                return redirect(url_for("settings"))

    return render_template(
        "settings.html", location=current_location(), form_data=form_data
    )

@app.errorhandler(404)
def not_found(error):
    return render_template(
        "error.html", message="We couldn't find that page."
    ), 404


@app.errorhandler(500)
def server_error(error):
    return render_template(
        "error.html", message="Something went wrong on our end. Please try again."
    ), 500


if __name__ == "__main__":
    app.run(debug=True, port=5622)  # debug=True is for local development only