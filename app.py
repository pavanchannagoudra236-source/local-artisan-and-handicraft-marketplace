
from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps

app = Flask(__name__)
app.secret_key = "change-this-to-a-long-random-secret"

DATABASE = "marketplace.db"


# ---------------------------------
# DATABASE CONNECTION
# ---------------------------------

def get_db():
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


# Create database tables
def initialize_database():

    db = get_db()

    db.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        artisan_id INTEGER NOT NULL,
        name TEXT NOT NULL,
        description TEXT,
        category TEXT,
        price REAL NOT NULL,
        image TEXT,
        FOREIGN KEY (artisan_id) REFERENCES users(id)
    );

    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER NOT NULL,
        total REAL NOT NULL,
        address TEXT NOT NULL,
        status TEXT DEFAULT 'Pending',
        FOREIGN KEY (customer_id) REFERENCES users(id)
    );

    CREATE TABLE IF NOT EXISTS order_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        quantity INTEGER NOT NULL,
        price REAL NOT NULL,
        FOREIGN KEY (order_id) REFERENCES orders(id),
        FOREIGN KEY (product_id) REFERENCES products(id)
    );
    """)

    # Create demo admin account
    admin = db.execute(
        "SELECT id FROM users WHERE email = ?",
        ("admin@craft.com",)
    ).fetchone()

    if not admin:
        db.execute("""
            INSERT INTO users(name,email,password,role)
            VALUES(?,?,?,?)
        """, (
            "Administrator",
            "admin@craft.com",
            generate_password_hash("admin123"),
            "admin"
        ))

    db.commit()
    db.close()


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

    db = get_db()

    products = db.execute("""
        SELECT products.*, users.name AS artisan_name
        FROM products
        JOIN users ON products.artisan_id = users.id
        ORDER BY products.id DESC
    """).fetchall()

    db.close()

    return render_template(
        "index.html",
        page="home",
        products=products
    )


# ---------------------------------
# 1. USER REGISTRATION
# ---------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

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

        db = get_db()

        try:
            db.execute("""
                INSERT INTO users(name,email,password,role)
                VALUES(?,?,?,?)
            """, (
                name,
                email,
                generate_password_hash(password),
                role
            ))

            db.commit()
            flash("Registration successful! Please login.")

        except sqlite3.IntegrityError:
            flash("Email already registered.")

        finally:
            db.close()

        return redirect(url_for("login"))

    return render_template("index.html", page="register")


# ---------------------------------
# 1. USER LOGIN
# ---------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"].strip().lower()
        password = request.form["password"]

        db = get_db()

        user = db.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        db.close()

        if user and check_password_hash(user["password"], password):

            session.clear()

            session["user_id"] = user["id"]
            session["name"] = user["name"]
            session["role"] = user["role"]

            if user["role"] == "artisan":
                return redirect(url_for("artisan"))

            elif user["role"] == "customer":
                return redirect(url_for("customer"))

            else:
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

    db = get_db()

    if request.method == "POST":

        name = request.form["name"].strip()
        description = request.form["description"].strip()
        category = request.form["category"]
        price = float(request.form["price"])
        image = request.form.get("image", "").strip()

        if not name or price <= 0:
            flash("Enter valid product details.")
            db.close()
            return redirect(url_for("artisan"))

        db.execute("""
            INSERT INTO products
            (artisan_id,name,description,category,price,image)
            VALUES(?,?,?,?,?,?)
        """, (
            session["user_id"],
            name,
            description,
            category,
            price,
            image
        ))

        db.commit()

        flash("Product uploaded successfully!")

    products = db.execute("""
        SELECT * FROM products
        WHERE artisan_id = ?
        ORDER BY id DESC
    """, (session["user_id"],)).fetchall()

    db.close()

    return render_template(
        "index.html",
        page="artisan",
        products=products
    )


# Delete artisan product
@app.route("/delete-product/<int:product_id>", methods=["POST"])
@login_required
@role_required("artisan")
def delete_product(product_id):

    db = get_db()

    db.execute("""
        DELETE FROM products
        WHERE id = ? AND artisan_id = ?
    """, (product_id, session["user_id"]))

    db.commit()
    db.close()

    flash("Product deleted.")
    return redirect(url_for("artisan"))


# ---------------------------------
# 3. CUSTOMER DASHBOARD
# ---------------------------------

@app.route("/customer")
@login_required
@role_required("customer")
def customer():

    db = get_db()

    orders = db.execute("""
        SELECT * FROM orders
        WHERE customer_id = ?
        ORDER BY id DESC
    """, (session["user_id"],)).fetchall()

    db.close()

    return render_template(
        "index.html",
        page="customer",
        orders=orders
    )


# ---------------------------------
# 4. PRODUCT MARKETPLACE
# ---------------------------------

@app.route("/marketplace")
def marketplace():

    search = request.args.get("search", "").strip()
    category = request.args.get("category", "")

    db = get_db()

    query = """
        SELECT products.*, users.name AS artisan_name
        FROM products
        JOIN users ON products.artisan_id = users.id
        WHERE products.name LIKE ?
    """

    values = ["%" + search + "%"]

    if category:
        query += " AND products.category = ?"
        values.append(category)

    query += " ORDER BY products.id DESC"

    products = db.execute(query, values).fetchall()

    db.close()

    return render_template(
        "index.html",
        page="marketplace",
        products=products
    )


# ---------------------------------
# 5. ADD TO SHOPPING CART
# ---------------------------------

@app.route("/add-cart/<int:product_id>", methods=["POST"])
@login_required
@role_required("customer")
def add_cart(product_id):

    db = get_db()

    product = db.execute(
        "SELECT id FROM products WHERE id = ?",
        (product_id,)
    ).fetchone()

    db.close()

    if not product:
        flash("Product not found.")
        return redirect(url_for("marketplace"))

    cart = session.get("cart", {})

    key = str(product_id)
    cart[key] = cart.get(key, 0) + 1

    session["cart"] = cart

    flash("Product added to cart!")

    return redirect(url_for("marketplace"))


# ---------------------------------
# DISPLAY SHOPPING CART
# ---------------------------------

@app.route("/cart")
@login_required
@role_required("customer")
def cart():

    cart_items = []
    total = 0

    db = get_db()

    for product_id, quantity in session.get("cart", {}).items():

        product = db.execute(
            "SELECT * FROM products WHERE id = ?",
            (int(product_id),)
        ).fetchone()

        if product:

            subtotal = product["price"] * quantity
            total += subtotal

            cart_items.append({
                "product": product,
                "quantity": quantity,
                "subtotal": subtotal
            })

    db.close()

    return render_template(
        "index.html",
        page="cart",
        cart_items=cart_items,
        total=total
    )


@app.route("/remove-cart/<int:product_id>", methods=["POST"])
@login_required
@role_required("customer")
def remove_cart(product_id):

    cart = session.get("cart", {})
    cart.pop(str(product_id), None)
    session["cart"] = cart

    return redirect(url_for("cart"))


# ---------------------------------
# 5. PLACE ORDER
# ---------------------------------

@app.route("/checkout", methods=["POST"])
@login_required
@role_required("customer")
def checkout():

    address = request.form["address"].strip()
    cart = session.get("cart", {})

    if not address or len(address) < 5 or not cart:
        flash("Enter a valid address and add products to your cart.")
        return redirect(url_for("cart"))

    db = get_db()

    try:
        db.execute("BEGIN IMMEDIATE")

        items = []
        total = 0

        for product_id, quantity in cart.items():

            product = db.execute(
                "SELECT * FROM products WHERE id = ?",
                (int(product_id),)
            ).fetchone()

            if not product:
                raise ValueError("Product unavailable.")

            if quantity < 1 or quantity > 100:
                raise ValueError("Invalid quantity.")

            subtotal = product["price"] * quantity
            total += subtotal

            items.append((product, quantity))

        cursor = db.execute("""
            INSERT INTO orders(customer_id,total,address,status)
            VALUES(?,?,?,'Pending')
        """, (
            session["user_id"],
            total,
            address
        ))

        order_id = cursor.lastrowid

        for product, quantity in items:

            db.execute("""
                INSERT INTO order_items
                (order_id,product_id,quantity,price)
                VALUES(?,?,?,?)
            """, (
                order_id,
                product["id"],
                quantity,
                product["price"]
            ))

        db.commit()

        session["cart"] = {}

        return redirect(url_for(
            "confirmation",
            order_id=order_id
        ))

    except Exception:
        db.rollback()
        flash("Unable to place order. Please try again.")
        return redirect(url_for("cart"))

    finally:
        db.close()


# ---------------------------------
# 6. ORDER CONFIRMATION
# ---------------------------------

@app.route("/confirmation/<int:order_id>")
@login_required
@role_required("customer")
def confirmation(order_id):

    db = get_db()

    order = db.execute("""
        SELECT * FROM orders
        WHERE id = ? AND customer_id = ?
    """, (
        order_id,
        session["user_id"]
    )).fetchone()

    db.close()

    if not order:
        flash("Order not found.")
        return redirect(url_for("customer"))

    return render_template(
        "index.html",
        page="confirmation",
        order=order
    )


# ---------------------------------
# ADMIN DASHBOARD
# ---------------------------------

@app.route("/admin")
@login_required
@role_required("admin")
def admin():

    db = get_db()

    users = db.execute(
        "SELECT id,name,email,role FROM users"
    ).fetchall()

    orders = db.execute("""
        SELECT orders.*, users.name AS customer_name
        FROM orders
        JOIN users ON orders.customer_id = users.id
        ORDER BY orders.id DESC
    """).fetchall()

    products = db.execute(
        "SELECT * FROM products"
    ).fetchall()

    db.close()

    return render_template(
        "index.html",
        page="admin",
        users=users,
        orders=orders,
        products=products
    )


# Update order delivery status
@app.route("/update-status/<int:order_id>", methods=["POST"])
@login_required
@role_required("admin")
def update_status(order_id):

    status = request.form["status"]

    allowed = [
        "Pending",
        "Confirmed",
        "Shipped",
        "Delivered",
        "Cancelled"
    ]

    if status not in allowed:
        flash("Invalid order status.")
        return redirect(url_for("admin"))

    db = get_db()

    db.execute(
        "UPDATE orders SET status = ? WHERE id = ?",
        (status, order_id)
    )

    db.commit()
    db.close()

    flash("Delivery status updated.")

    return redirect(url_for("admin"))


# ---------------------------------
# START WEBSITE
# ---------------------------------

if __name__ == "__main__":

    initialize_database()

    app.run(debug=True)
