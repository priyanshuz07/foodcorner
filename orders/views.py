from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from django.conf import settings

from . import services
from .forms import CheckoutForm, RegisterForm
from .models import CartItem, Category, FoodItem, Order


def _is_ajax(request):
    return request.headers.get("X-Requested-With") == "XMLHttpRequest"


def _safe_next(request, default="menu"):
    target = request.POST.get("next") or request.GET.get("next")
    if target and url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()}):
        return target
    return default


def _clamp_quantity(raw, minimum=0):
    try:
        qty = int(raw)
    except (TypeError, ValueError):
        qty = 1
    return max(minimum, min(qty, settings.MAX_QUANTITY_PER_ITEM))


# --- public pages -----------------------------------------------------------
def home(request):
    featured = FoodItem.objects.filter(is_available=True, is_featured=True).select_related("category")[:6]
    categories = Category.objects.all()
    return render(request, "orders/home.html", {"featured": featured, "categories": categories})


def menu(request):
    categories = Category.objects.all()
    active = request.GET.get("category", "")
    items = FoodItem.objects.select_related("category")
    active_category = None
    if active:
        active_category = categories.filter(slug=active).first()
        if active_category:
            items = items.filter(category=active_category)
    return render(
        request,
        "orders/menu.html",
        {"items": items, "categories": categories, "active_category": active_category},
    )


def register(request):
    if request.user.is_authenticated:
        return redirect("home")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f"Welcome to FoodCorner, {user.first_name}!")
        return redirect("menu")
    return render(request, "registration/register.html", {"form": form})


# --- cart (all views operate only on request.user's own cart) ----------------
@login_required
def cart_detail(request):
    cart = services.get_cart(request.user)
    lines = services.cart_lines(cart)
    totals = services.calculate_totals((l.food.price, l.quantity) for l in lines)
    return render(
        request,
        "orders/cart.html",
        {
            "lines": lines,
            "totals": totals,
            "free_threshold": settings.FREE_DELIVERY_THRESHOLD,
            "max_qty": settings.MAX_QUANTITY_PER_ITEM,
        },
    )


@login_required
@require_POST
def cart_add(request, food_id):
    food = get_object_or_404(FoodItem, pk=food_id)
    if not food.is_available:
        message, ok = f"{food.name} is sold out right now.", False
    else:
        cart = services.get_cart(request.user)
        item, _ = CartItem.objects.get_or_create(cart=cart, food=food, defaults={"quantity": 0})
        item.quantity = min(item.quantity + _clamp_quantity(request.POST.get("quantity", 1), 1), settings.MAX_QUANTITY_PER_ITEM)
        item.save()
        message, ok = f"{food.name} added to your cart.", True
    if _is_ajax(request):
        count = services.get_cart(request.user).item_count
        return JsonResponse({"ok": ok, "message": message, "count": count}, status=200 if ok else 409)
    (messages.success if ok else messages.error)(request, message)
    return redirect(_safe_next(request))


@login_required
@require_POST
def cart_update(request, item_id):
    item = get_object_or_404(CartItem, pk=item_id, cart__user=request.user)
    qty = _clamp_quantity(request.POST.get("quantity"), 0)
    if qty == 0:
        item.delete()
        messages.info(request, f"{item.food.name} removed from your cart.")
    else:
        item.quantity = qty
        item.save()
    return redirect("cart")


@login_required
@require_POST
def cart_remove(request, item_id):
    item = get_object_or_404(CartItem, pk=item_id, cart__user=request.user)
    name = item.food.name
    item.delete()
    messages.info(request, f"{name} removed from your cart.")
    return redirect("cart")


# --- checkout & orders ------------------------------------------------------
@login_required
def checkout(request):
    cart = services.get_cart(request.user)
    lines = services.cart_lines(cart)
    if not lines:
        messages.info(request, "Your cart is empty. Add something tasty first.")
        return redirect("menu")
    totals = services.calculate_totals((l.food.price, l.quantity) for l in lines)

    initial = {"full_name": request.user.get_full_name() or request.user.first_name}
    form = CheckoutForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        try:
            order = services.place_order(request.user, form.cleaned_data)
        except services.CheckoutError as exc:
            messages.error(request, str(exc))
            return redirect("cart")
        messages.success(request, f"Order {order.number} placed. Pay cash when it arrives.")
        return redirect(order.get_absolute_url())
    return render(request, "orders/checkout.html", {"form": form, "lines": lines, "totals": totals})


@login_required
def order_history(request):
    orders = Order.objects.filter(user=request.user).prefetch_related("items")
    return render(request, "orders/order_history.html", {"orders": orders})


@login_required
def order_detail(request, pk):
    # Another customer's order id gives a 404, never their data.
    order = get_object_or_404(Order.objects.prefetch_related("items"), pk=pk, user=request.user)
    return render(request, "orders/order_detail.html", {"order": order})
