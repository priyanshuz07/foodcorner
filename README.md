# FoodCorner

A small, independent restaurant ordering website built with Django. Customers browse the menu, fill a cart, and place a demo **Cash on Delivery** order. The restaurant manages food items and order status from the Django admin.

No real payments, no delivery integrations, no external services. Prices are in INR and use `Decimal` throughout.

## Requirements

- Python 3.10 or newer
- Nothing else: Django 5.2 LTS and Pillow are installed from `requirements.txt`

## Setup

**Windows**

```bat
setup.bat
.venv\Scripts\activate
python manage.py createsuperuser
run.bat
```

**macOS / Linux**

```bash
./setup.sh
source .venv/bin/activate
python manage.py createsuperuser
./run.sh
```

Or by hand:

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_menu         # 10 sample dishes + locally drawn images
python manage.py createsuperuser
python manage.py runserver         # defaults to http://127.0.0.1:8010/
```

Open **http://127.0.0.1:8010/** for the site and **http://127.0.0.1:8010/admin/** for the kitchen admin.

## What it does

| Area | Details |
|---|---|
| Accounts | Register, sign in, log out (logout is a POST). Passwords use Django's validators. |
| Menu | Food name, image, category and price in INR (Indian digit grouping). Category buttons filter the menu. Sold-out items are shown but cannot be ordered. |
| Cart | Stored in the database per user. Add, change quantity (1 to 20), remove. Only the owner can change their cart lines. |
| Pricing | Calculated on the server from current database prices: subtotal + delivery fee (₹40, free from ₹500). Prices or totals posted by the browser are ignored. |
| Checkout | Delivery name, mobile (10 digits), address, city, PIN code. Places a Cash on Delivery order and clears the cart. Item names and prices are copied onto the order, so later menu edits never change old orders. |
| Orders | Customers see only their own history and order pages (another customer's order URL returns 404). |
| Admin | Add/edit food items and categories (price, image, availability, featured). Orders can be viewed and their **status** changed (inline in the list, or with bulk actions). Totals and addresses are read-only. |

Order statuses: Order placed, Confirmed, Being prepared, Out for delivery, Delivered, Cancelled.

Business rules live in `food_config/settings.py`: `DELIVERY_FEE`, `FREE_DELIVERY_THRESHOLD`, `MAX_QUANTITY_PER_ITEM`.

## Isolation from other Django projects

- Own folder, own `.venv`, own `manage.py`, project `food_config`, app `orders`.
- Own SQLite database at `BASE_DIR / "db.sqlite3"`.
- A unique `SECRET_KEY` is generated on first run into `.secret_key` (not committed) and reused on every restart. Set `FOODCORNER_SECRET_KEY` to override.
- `SESSION_COOKIE_NAME = "foodcorner_session"`, `CSRF_COOKIE_NAME = "foodcorner_csrf"`, both cookie domains unset (host-only). Sessions are database-backed, and flash messages are kept in the session, so no generic cookie names such as `sessionid`, `csrftoken` or `messages` are used.
- Browsers share cookies between ports on the same host, so these unique names are what stop FoodCorner from signing you in or out of another Django project on `127.0.0.1`.
- No imports from, or connections to, any other project.

## Tests

```bash
python manage.py check
python manage.py test
```

The tests cover isolation settings, registration/login/logout, menu display, Decimal money maths, cart add/update/remove, cart privacy between users, checkout, price tampering, sold-out items, order history privacy and admin permissions.

## Project layout

```
FoodCorner/
├── manage.py
├── requirements.txt
├── food_config/            settings, urls, wsgi/asgi
├── orders/                 models, views, forms, services (money maths), admin, tests
│   ├── management/commands/seed_menu.py
│   └── placeholder_art.py  draws the sample food images with Pillow
├── templates/              base.html, orders/*, registration/*
├── static/                 css/style.css, js/app.js, img/favicon.svg
└── media/food/             food images (uploads from the admin go here too)
```

## Notes

- This is a development setup (`DEBUG` is on by default). Do not expose it to the internet as is.
- Re-run `python manage.py seed_menu --regenerate-images` to redraw the sample images.
