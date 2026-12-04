from functools import wraps
import os

from dotenv import load_dotenv
from flask import Flask, flash, redirect, render_template, request, session, url_for
from supabase import Client, create_client
from werkzeug.security import check_password_hash, generate_password_hash

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "craftconnect-secret-key-change-in-production")

SUPABASE_URL = os.getenv("SUPABASE_URL", "").strip()
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "").strip()
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()


# ---------------------------------
# SUPABASE CLIENT HELPERS
# ---------------------------------

def has_service_role() -> bool:
    """Return True when the server-side service role key is configured."""
    return bool(SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY)


def get_supabase(admin: bool = False) -> Client:
    """Create a Supabase client using service_role (server) or publishable key."""
    if not SUPABASE_URL:
        raise RuntimeError("SUPABASE_URL is not configured in .env")

    key = SUPABASE_SERVICE_ROLE_KEY if (admin and SUPABASE_SERVICE_ROLE_KEY) else SUPABASE_KEY
    if not key:
        raise RuntimeError("SUPABASE_KEY is not configured in .env")

    return create_client(SUPABASE_URL, key)


def _format_products(rows: list[dict]) -> list[dict]:
    """Normalize joined artisan name and numeric price for templates."""
    formatted = []
    for row in rows:
        item = dict(row)
        user_info = item.pop("users", None)
        if isinstance(user_info, dict):
            item["artisan_name"] = user_info.get("name", "Local Artisan")
        else:
            item["artisan_name"] = item.get("artisan_name") or "Local Artisan"
        item["price"] = float(item["price"])
        formatted.append(item)
    return formatted


def _require_service_role_flash() -> bool:
    """Flash a setup hint if SUPABASE_SERVICE_ROLE_KEY is missing."""
    if not has_service_role():
        flash(
            "Add SUPABASE_SERVICE_ROLE_KEY to your .env file "
            "(Supabase Dashboard -> Project Settings -> API Keys) to enable accounts and orders."
        )
        return False
    return True


# ---------------------------------
# LOGIN PROTECTION
# ---------------------------------

def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please login first.")
            return redirect(url_for("login"))
        return function(*args, **kwargs)
    return wrapper


def role_required(role):
    def decorator(function):
        @wraps(function)
        def wrapper(*args, **kwargs):
            if session.get("role") != role:
                flash("You are not authorized to access this page.")
                return redirect(url_for("home"))
            return function(*args, **kwargs)
        return wrapper
    return decorator


# ---------------------------------
# HOME PAGE
# ---------------------------------

@app.route("/")
def home():
    sb = get_supabase(admin=has_service_role())
    select_cols = "*, users(name)" if has_service_role() else "*"
    res = sb.table("products").select(select_cols).order("id", desc=True).execute()
    products = _format_products(res.data or [])

    return render_template("index.html", page="home", products=products)


# ---------------------------------
# 1. USER REGISTRATION
# ---------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        if not _require_service_role_flash():
            return redirect(url_for("register"))

        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        role = request.form["role"]

        if not name or len(password) < 8:
            flash("Enter a name and a password of at least 8 characters.")
            return redirect(url_for("register"))

        if role not in ["customer", "artisan"]:
            flash("Invalid account type.")
            return redirect(url_for("register"))

        sb = get_supabase(admin=True)
        existing = sb.table("users").select("id").eq("email", email).execute()
        if existing.data:
            flash("Email already registered.")
            return redirect(url_for("login"))

        sb.table("users").insert({
            "name": name,
            "email": email,
            "password": generate_password_hash(password),
            "role": role,
        }).execute()

        flash("Registration successful! Please login.")
        return redirect(url_for("login"))

    return render_template("index.html", page="register")


# ---------------------------------
# 1. USER LOGIN
# ---------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if not _require_service_role_flash():
            return redirect(url_for("login"))

        email = request.form["email"].strip().lower()
        password = request.form["password"]

        sb = get_supabase(admin=True)
        res = sb.table("users").select("*").eq("email", email).limit(1).execute()
        user = res.data[0] if res.data else None

        if user and check_password_hash(user["password"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["name"] = user["name"]
            session["role"] = user["role"]

            if user["role"] == "artisan":
                return redirect(url_for("artisan"))
            if user["role"] == "customer":
                return redirect(url_for("customer"))
            return redirect(url_for("admin"))

        flash("Invalid email or password.")

    return render_template("index.html", page="login")


# ---------------------------------
# LOGOUT
# ---------------------------------

@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully.")
    return redirect(url_for("home"))


# ---------------------------------
# 2. ARTISAN DASHBOARD
# ---------------------------------

@app.route("/artisan", methods=["GET", "POST"])
@login_required
@role_required("artisan")
def artisan():
    if not _require_service_role_flash():
        return redirect(url_for("home"))

    sb = get_supabase(admin=True)

    if request.method == "POST":
        name = request.form["name"].strip()
        description = request.form["description"].strip()
        category = request.form["category"]
        try:
            price = float(request.form["price"])
        except ValueError:
            price = 0.0
        image = request.form.get("image", "").strip()

        if not name or price <= 0:
            flash("Enter valid product details.")
            return redirect(url_for("artisan"))

        sb.table("products").insert({
            "artisan_id": session["user_id"],
            "name": name,
            "description": description,
            "category": category,
            "price": price,
            "image": image,
        }).execute()

        flash("Product uploaded successfully!")

    res = (
        sb.table("products")
        .select("*")
        .eq("artisan_id", session["user_id"])
        .order("id", desc=True)
        .execute()
    )
    products = _format_products(res.data or [])

    return render_template("index.html", page="artisan", products=products)


@app.route("/delete-product/<int:product_id>", methods=["POST"])
@login_required
@role_required("artisan")
def delete_product(product_id):
    if not _require_service_role_flash():
        return redirect(url_for("artisan"))

    sb = get_supabase(admin=True)
    sb.table("products").delete().eq("id", product_id).eq("artisan_id", session["user_id"]).execute()

    flash("Product deleted.")
    return redirect(url_for("artisan"))


# ---------------------------------
# 3. CUSTOMER DASHBOARD
# ---------------------------------

@app.route("/customer")
@login_required
@role_required("customer")
def customer():
    if not _require_service_role_flash():
        return redirect(url_for("home"))

    sb = get_supabase(admin=True)
    res = (
        sb.table("orders")
        .select("*")
        .eq("customer_id", session["user_id"])
        .order("id", desc=True)
        .execute()
    )
    orders = res.data or []

    return render_template("index.html", page="customer", orders=orders)


# ---------------------------------
# 4. PRODUCT MARKETPLACE
# ---------------------------------

@app.route("/marketplace")
def marketplace():
    search = request.args.get("search", "").strip()
    category = request.args.get("category", "")

    sb = get_supabase(admin=has_service_role())
    select_cols = "*, users(name)" if has_service_role() else "*"
    query = sb.table("products").select(select_cols)

    if search:
        query = query.ilike("name", f"%{search}%")
    if category:
        query = query.eq("category", category)

    res = query.order("id", desc=True).execute()
    products = _format_products(res.data or [])

    return render_template("index.html", page="marketplace", products=products)


# ---------------------------------
# 5. ADD TO SHOPPING CART
# ---------------------------------

@app.route("/add-cart/<int:product_id>", methods=["POST"])
@login_required
@role_required("customer")
def add_cart(product_id):
    sb = get_supabase(admin=has_service_role())
    res = sb.table("products").select("id").eq("id", product_id).limit(1).execute()
    if not res.data:
        flash("Product not found.")
        return redirect(url_for("marketplace"))

    cart_data = session.get("cart", {})
    key = str(product_id)
    cart_data[key] = cart_data.get(key, 0) + 1
    session["cart"] = cart_data

    flash("Product added to cart!")
    return redirect(url_for("marketplace"))


# ---------------------------------
# DISPLAY SHOPPING CART
# ---------------------------------

@app.route("/cart")
@login_required
@role_required("customer")
def cart():
    cart_data = session.get("cart", {})
    cart_items = []
    total = 0.0

    if cart_data:
        sb = get_supabase(admin=has_service_role())
        product_ids = [int(pid) for pid in cart_data.keys()]
        res = sb.table("products").select("*").in_("id", product_ids).execute()
        products_by_id = {p["id"]: p for p in (res.data or [])}

        for pid_str, quantity in cart_data.items():
            product = products_by_id.get(int(pid_str))
            if product:
                price = float(product["price"])
                subtotal = price * quantity
                total += subtotal
                cart_items.append({
                    "product": {**product, "price": price},
                    "quantity": quantity,
                    "subtotal": round(subtotal, 2),
                })

    return render_template("index.html", page="cart", cart_items=cart_items, total=round(total, 2))


@app.route("/remove-cart/<int:product_id>", methods=["POST"])
@login_required
@role_required("customer")
def remove_cart(product_id):
    cart_data = session.get("cart", {})
    cart_data.pop(str(product_id), None)
    session["cart"] = cart_data
    return redirect(url_for("cart"))


# ---------------------------------
# 5. PLACE ORDER
# ---------------------------------

@app.route("/checkout", methods=["POST"])
@login_required
@role_required("customer")
def checkout():
    if not _require_service_role_flash():
        return redirect(url_for("cart"))

    address = request.form["address"].strip()
    cart_data = session.get("cart", {})

    if not address or len(address) < 5 or not cart_data:
        flash("Enter a valid address and add products to your cart.")
        return redirect(url_for("cart"))

    sb = get_supabase(admin=True)

    try:
        product_ids = [int(pid) for pid in cart_data.keys()]
        res = sb.table("products").select("*").in_("id", product_ids).execute()
        products_by_id = {p["id"]: p for p in (res.data or [])}

        items = []
        total = 0.0

        for pid_str, quantity in cart_data.items():
            product = products_by_id.get(int(pid_str))
            if not product:
                raise ValueError("Product unavailable.")
            if quantity < 1 or quantity > 100:
                raise ValueError("Invalid quantity.")

            price = float(product["price"])
            total += price * quantity
            items.append((product["id"], quantity, price))

        order_res = sb.table("orders").insert({
            "customer_id": session["user_id"],
            "total": round(total, 2),
            "address": address,
            "status": "Pending",
        }).execute()

        order_id = order_res.data[0]["id"]

        order_items_payload = [
            {
                "order_id": order_id,
                "product_id": prod_id,
                "quantity": qty,
                "price": price,
            }
            for prod_id, qty, price in items
        ]
        sb.table("order_items").insert(order_items_payload).execute()

        session["cart"] = {}
        return redirect(url_for("confirmation", order_id=order_id))

    except Exception:
        flash("Unable to place order. Please try again.")
        return redirect(url_for("cart"))


# ---------------------------------
# 6. ORDER CONFIRMATION
# ---------------------------------

@app.route("/confirmation/<int:order_id>")
@login_required
@role_required("customer")
def confirmation(order_id):
    if not _require_service_role_flash():
        return redirect(url_for("customer"))

    sb = get_supabase(admin=True)
    res = (
        sb.table("orders")
        .select("*")
        .eq("id", order_id)
        .eq("customer_id", session["user_id"])
        .limit(1)
        .execute()
    )
    order = res.data[0] if res.data else None

    if not order:
        flash("Order not found.")
        return redirect(url_for("customer"))

    return render_template("index.html", page="confirmation", order=order)


# ---------------------------------
# ADMIN DASHBOARD
# ---------------------------------

@app.route("/admin")
@login_required
@role_required("admin")
def admin():
    if not _require_service_role_flash():
        return redirect(url_for("home"))

    sb = get_supabase(admin=True)

    users = (sb.table("users").select("id, name, email, role").execute().data) or []
    raw_orders = (
        sb.table("orders")
        .select("*, users(name)")
        .order("id", desc=True)
        .execute()
        .data
    ) or []

    orders = []
    for o in raw_orders:
        order_item = dict(o)
        user_info = order_item.pop("users", None)
        order_item["customer_name"] = user_info.get("name", "Customer") if isinstance(user_info, dict) else "Customer"
        orders.append(order_item)

    products = (sb.table("products").select("*").execute().data) or []

    return render_template(
        "index.html",
        page="admin",
        users=users,
        orders=orders,
        products=products,
    )


@app.route("/update-status/<int:order_id>", methods=["POST"])
@login_required
@role_required("admin")
def update_status(order_id):
    if not _require_service_role_flash():
        return redirect(url_for("admin"))

    status = request.form["status"]
    allowed = ["Pending", "Confirmed", "Shipped", "Delivered", "Cancelled"]

    if status not in allowed:
        flash("Invalid order status.")
        return redirect(url_for("admin"))

    sb = get_supabase(admin=True)
    sb.table("orders").update({"status": status}).eq("id", order_id).execute()

    flash("Delivery status updated.")
    return redirect(url_for("admin"))


# ---------------------------------
# START WEBSITE
# ---------------------------------

if __name__ == "__main__":
    print("CraftConnect (Supabase Backend) starting at http://127.0.0.1:5000")
    app.run(debug=True, port=5000)
