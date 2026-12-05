#!/usr/bin/env bash
# One-time setup for FoodCorner (macOS / Linux). Run from inside the FoodCorner folder.
set -e
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_menu
echo
echo "Now create your admin login:  python manage.py createsuperuser"
echo "Then start the site with:      ./run.sh"
