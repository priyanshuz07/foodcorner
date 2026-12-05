from decimal import Decimal

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand

from orders import placeholder_art
from orders.models import Category, FoodItem

CATEGORIES = [("Starters", 1), ("Main course", 2), ("Fast food", 3), ("Desserts & drinks", 4)]

# slug, name, category, price (INR), veg, featured, description
ITEMS = [
    ("paneer-tikka", "Paneer Tikka", "Starters", "220.00", True, True, "Cottage cheese cubes marinated in spiced curd and charred in the tandoor."),
    ("veg-spring-rolls", "Veg Spring Rolls", "Starters", "150.00", True, False, "Crisp golden rolls stuffed with cabbage, carrot and noodles. Served with chilli sauce."),
    ("chicken-65", "Chicken 65", "Starters", "260.00", False, False, "Spicy, curry-leaf fried chicken bites with a sharp red chilli kick."),
    ("butter-chicken", "Butter Chicken", "Main course", "320.00", False, True, "Tandoori chicken in a silky tomato and butter gravy. Best with naan."),
    ("dal-makhani", "Dal Makhani", "Main course", "240.00", True, False, "Black lentils simmered overnight with cream and butter."),
    ("chicken-biryani", "Hyderabadi Chicken Biryani", "Main course", "299.00", False, True, "Long-grain basmati layered with marinated chicken and saffron. Served with raita."),
    ("margherita-pizza", "Margherita Pizza", "Fast food", "249.00", True, True, "Hand-stretched base, tomato sauce, mozzarella and fresh basil."),
    ("classic-veg-burger", "Classic Veg Burger", "Fast food", "129.00", True, False, "Crunchy veg patty, cheese slice, lettuce and our house sauce in a toasted bun."),
    ("gulab-jamun", "Gulab Jamun", "Desserts & drinks", "90.00", True, False, "Four warm milk dumplings soaked in cardamom sugar syrup."),
    ("mango-lassi", "Mango Lassi", "Desserts & drinks", "110.00", True, True, "Thick chilled yoghurt drink blended with Alphonso mango pulp."),
]


class Command(BaseCommand):
    help = "Create the FoodCorner categories and 10 sample food items with locally generated images."

    def add_arguments(self, parser):
        parser.add_argument("--regenerate-images", action="store_true", help="Redraw images even if they exist.")

    def handle(self, *args, **opts):
        cats = {}
        for name, order in CATEGORIES:
            cats[name], _ = Category.objects.update_or_create(name=name, defaults={"sort_order": order})
        for slug, name, cat, price, veg, featured, desc in ITEMS:
            item, created = FoodItem.objects.get_or_create(
                slug=slug,
                defaults=dict(name=name, category=cats[cat], price=Decimal(price), is_veg=veg, is_featured=featured, description=desc),
            )
            if not item.image or opts["regenerate_images"]:
                item.image.save(f"{slug}.png", ContentFile(placeholder_art.render(slug)), save=True)
            self.stdout.write(f"{'created' if created else 'exists '}  {name}  ₹{item.price}")
        self.stdout.write(self.style.SUCCESS("Sample menu is ready."))
