# CampFlow

CampFlow is a simple operations dashboard for small summer camp and event directors. It replaces the mix of spreadsheets, paper schedules, and weather apps with one place to register campers, schedule activities, track the budget, and check the weather for outdoor events.

## What it does

- **Dashboard:** enrollment, revenue collected, payments pending, expenses, and projected profit at a glance.
- **Campers:** register campers and mark payments as received.
- **Schedule:** add activities. The app blocks double-booked locations and flags overlapping times.
- **Settings:** enter your camp's location once. The app verifies it with the weather service and remembers it until you change it.
- **Weather check:** for outdoor activities, fetches the forecast for your saved location through the server, rates the risk (OK, Watch, or Risky), and saves the result.
- **Parent notice:** generates a ready-to-edit notice for parents that changes with the weather risk.
- **Budget:** log expenses by category and see spending breakdowns and projected profit.

## Tech stack

- Python 3 and Flask (Jinja templates)
- SQLite for storage
- Custom CSS and vanilla JavaScript (client-side form validation)
- OpenWeatherMap 5-day forecast API

## Installation

1. Clone the repository and open the project folder.
2. Create and activate a virtual environment:

   ```
   python -m venv venv
   venv\Scripts\activate          # Windows
   source venv/bin/activate       # Mac/Linux
   ```

3. Install the requirements:

   ```
   python -m pip install -r requirements.txt
   ```

4. Copy `.env.example` to a new file named `.env` and fill in the values (see below).
5. Load the demo data (fictional camp):

   ```
   python seed.py
   ```

6. Start the app:

   ```
   python app.py
   ```

7. Open http://127.0.0.1:5622 in your browser.
8. Go to **Settings** and enter your camp's location (for example `Auburn,AL,US`) so weather checks use the right forecast.

## Environment variables

| Variable | Required | Description |
|---|---|---|
| `SECRET_KEY` | Yes | Long random string used by Flask to protect session data. Generate one with `python -c "import secrets; print(secrets.token_hex(32))"` |
| `WEATHER_API_KEY` | For weather | Free API key from [OpenWeatherMap](https://openweathermap.org/api) |
| `CAMP_LOCATION` | Optional | Default location for forecasts, written as `City,StateCode,US`. The location saved on the Settings page takes priority. |

Secrets live only in your local `.env` file, which is listed in `.gitignore` and never committed.

## Project structure

```
app.py          Flask routes
logic.py        Business logic: validation, conflict detection, finances, weather risk
services.py     Outside service calls (OpenWeatherMap) and error handling
database.py     SQLite access (campers, activities, expenses, settings) with parameterized queries
config.py       Loads environment variables
seed.py         Fills the database with fictional camp data
templates/      Jinja pages (shared base layout)
static/         CSS and JavaScript
```

## Security notes

- Secrets are loaded from environment variables, never hard-coded.
- All outside API calls are made from the Flask server, never from browser JavaScript.
- Input is validated in the browser for convenience and again on the server for safety.
- Database queries use parameterized statements.
- Service errors show friendly messages and never expose API keys.

## Known limitations and future ideas

- Forecasts are limited to the next 5 days.
- Forms do not yet include CSRF tokens (Flask-WTF would be the next step for production).
- Possible additions: staff scheduling, email or text delivery of notices, and online payments.