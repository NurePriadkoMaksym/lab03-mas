"""Точка входу ADK: app для agents-cli playground і fast_api_app."""

import os

from dotenv import load_dotenv
from google.adk.apps import App
from google.adk.models import Gemini
from google.genai import types

from .workflow import build_workflow

load_dotenv()

MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")


def make_model(name: str = MODEL_NAME) -> Gemini:
    """Справжня модель Gemini з повторними спробами на 429/5xx."""
    return Gemini(
        model=name,
        retry_options=types.HttpRetryOptions(attempts=4, initial_delay=2.0),
    )


root_agent = build_workflow(make_model())

app = App(
    root_agent=root_agent,
    name="app",  # має збігатися з назвою каталогу агента
)
