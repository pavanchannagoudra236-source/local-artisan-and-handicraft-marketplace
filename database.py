import sqlite3
import os
from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "marketplace.db")

def get_connection():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection

def create_tables():
    connection = get_connection()

    connection.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT NOT NULL CHECK (role IN ('admin', 'artisan', 'customer')),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        artisan_id INTEGER NOT NULL,
        name TEXT NOT NULL,
        description TEXT,
        category TEXT,
        price REAL NOT NULL CHECK (price > 0),
        image TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (artisan_id) REFERENCES users(id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS cart (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        quantity INTEGER NOT NULL DEFAULT 1 CHECK (quantity > 0),
        UNIQUE(customer_id, product_id),
        FOREIGN KEY (customer_id) REFERENCES users(id) ON DELETE CASCADE,
        FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER NOT NULL,
        total REAL NOT NULL,
        address TEXT NOT NULL,
        status TEXT DEFAULT 'Pending',
        order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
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

    # Seed Admin User if not exists
    admin = connection.execute("SELECT id FROM users WHERE email = ?", ("admin@craft.com",)).fetchone()
    if not admin:
        connection.execute("""
            INSERT INTO users(name, email, password, role)
            VALUES(?, ?, ?, ?)
        """, (
            "Administrator",
            "admin@craft.com",
            generate_password_hash("admin123"),
            "admin"
        ))

    # Seed Demo Artisan
    artisan = connection.execute("SELECT id FROM users WHERE email = ?", ("priya@craft.com",)).fetchone()
    if not artisan:
        cursor = connection.execute("""
            INSERT INTO users(name, email, password, role)
            VALUES(?, ?, ?, ?)
        """, (
            "Priya Sharma (Artisan)",
            "priya@craft.com",
            generate_password_hash("artisan123"),
            "artisan"
        ))
        artisan_id = cursor.lastrowid
    else:
        artisan_id = artisan["id"]

    # Seed Demo Customer
    customer = connection.execute("SELECT id FROM users WHERE email = ?", ("rahul@craft.com",)).fetchone()
    if not customer:
        connection.execute("""
            INSERT INTO users(name, email, password, role)
            VALUES(?, ?, ?, ?)
        """, (
            "Rahul Verma (Customer)",
            "rahul@craft.com",
            generate_password_hash("customer123"),
            "customer"
        ))

    # Seed Initial Products if empty
    existing_products = connection.execute("SELECT COUNT(*) AS count FROM products").fetchone()
    if existing_products["count"] == 0:
        sample_products = [
            (
                artisan_id,
                "Handcrafted Terracotta Clay Pot",
                "Eco-friendly, naturally cooled handcrafted terracotta water & plant pot with traditional motifs.",
                "Pottery",
                450.00,
                "https://images.unsplash.com/photo-1578749556568-bc2c40e68b61?auto=format&fit=crop&w=600&q=80"
            ),
            (
                artisan_id,
                "Traditional Kundan Choker Necklace",
                "Authentic handcrafted brass and bead jewellery set made with intricate Rajasthani enamel work.",
                "Jewellery",
                1250.00,
                "https://images.unsplash.com/photo-1599643478518-a784e5dc4c8f?auto=format&fit=crop&w=600&q=80"
            ),
            (
                artisan_id,
                "Carved Sheesham Wood Coaster Set",
                "Set of 6 hand-carved floral coasters with a wooden holder, coated in natural beeswax polish.",
                "Wood Crafts",
                380.00,
                "https://images.unsplash.com/photo-1615529182904-14819c35db37?auto=format&fit=crop&w=600&q=80"
            ),
            (
                artisan_id,
                "Woven Bamboo Storage Basket",
                "Hand-woven sustainable bamboo cane basket for organizing fruits, bread, or home decor items.",
                "Bamboo Crafts",
                520.00,
                "https://images.unsplash.com/photo-1597484661643-2f5fef640dd1?auto=format&fit=crop&w=600&q=80"
            ),
            (
                artisan_id,
                "Madhubani Tree of Life Folk Painting",
                "Original acrylic and natural dye handmade folk painting on handmade paper with frame.",
                "Paintings",
                1850.00,
                "https://images.unsplash.com/photo-1579783900882-c0d3dad7b119?auto=format&fit=crop&w=600&q=80"
            ),
            (
                artisan_id,
                "Glazed Ceramic Coffee Mug Pair",
                "Wheel-thrown studio pottery ceramic mugs with oceanic dual-tone glaze, microwave safe.",
                "Pottery",
                650.00,
                "https://images.unsplash.com/photo-1514432324607-a09d9b4aefdd?auto=format&fit=crop&w=600&q=80"
            )
        ]

        connection.executemany("""
            INSERT INTO products(artisan_id, name, description, category, price, image)
            VALUES(?, ?, ?, ?, ?, ?)
        """, sample_products)

    connection.commit()
    connection.close()
    print("Database initialized successfully with demo accounts and artisan products!")

if __name__ == "__main__":
    create_tables()
