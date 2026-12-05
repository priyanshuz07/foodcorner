#!/usr/bin/env python
"""Django's command-line utility for FoodCorner."""
import os
import sys


def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "food_config.settings")
    try:
        from django.core.management import execute_from_command_line
        from django.core.management.commands.runserver import Command as Runserver
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Activate the project's .venv and run "
            "'pip install -r requirements.txt'."
        ) from exc
    # FoodCorner always runs on http://127.0.0.1:8010/ by default.
    Runserver.default_addr = "127.0.0.1"
    Runserver.default_port = "8010"
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
