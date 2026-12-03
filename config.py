"""Loads all configuration from environment variables.

Secrets live in a local .env file (never committed). This module is the
only place the rest of the app reads them from.
"""
import os
from dotenv import load_dotenv

load_dotenv()  # reads the .env file into environment variables

SECRET_KEY = os.environ.get("SECRET_KEY")
WEATHER_API_KEY = os.environ.get("WEATHER_API_KEY")

# Fail early with a clear message instead of running with an insecure default.
if not SECRET_KEY:
    raise RuntimeError(
        "SECRET_KEY is missing. Copy .env.example to .env and set a value."
    )

CAMP_LOCATION = os.environ.get("CAMP_LOCATION")