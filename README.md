# 🪷 CraftConnect - Local Artisan & Handicraft Marketplace

CraftConnect is a full-stack Flask web application powered by a **Supabase (PostgreSQL)** backend, designed to connect local artisans with customers. It provides user management, product listings, category filtering, a shopping cart, order placement, and an administrative order management system.

---

## 📁 Project Structure

```text
craftconnect/
│
├── app.py                  # Core Flask application & Supabase integration
├── supabase_schema.sql     # PostgreSQL schema, indexes & RLS policies
├── .env.example            # Environment variables template
├── requirements.txt        # Python dependencies (Flask, Werkzeug, supabase, python-dotenv)
├── run.bat                 # 1-Click launcher for Windows
├── README.md               # Documentation & usage guide
│
├── templates/
│   └── index.html          # All pages (Home, Marketplace, Dashboards, Cart)
│
└── static/
    ├── style.css           # Earthy artisanal theme styling & responsive layout
    └── script.js           # Client-side validation & interactions
```

---

## 🗄️ Supabase Backend Setup

1. Create a `.env` file from `.env.example`:
   ```bash
   copy .env.example .env
   ```
2. Fill in your Supabase project credentials in `.env`:
   - `SUPABASE_URL`: Your project API URL
   - `SUPABASE_KEY`: Your publishable key (`sb_publishable_...`)
   - `SUPABASE_SERVICE_ROLE_KEY`: Your secret/service_role key from **Supabase Dashboard → Project Settings → API Keys** (kept private on the Flask server, never exposed to browsers)
3. Apply [`supabase_schema.sql`](supabase_schema.sql) to your Supabase database (already applied if using the connected project).

---

## 🚀 How to Run the Website (Easy Steps)

### Method 1: One-Click Run (Windows)
Simply double-click the **`run.bat`** file located in this directory.

### Method 2: Command Line
1. Open PowerShell or Command Prompt.
2. Navigate to this project folder:
   ```powershell
   cd C:\Users\DELL\.gemini\antigravity\scratch\craftconnect
   ```
3. Install dependencies:
   ```bash
   python -m pip install -r requirements.txt
   ```
4. Start the server:
   ```bash
   python app.py
   ```
5. Open your web browser and visit:
   👉 **`http://127.0.0.1:5000`**

---

## 🔑 Demo Accounts & Roles

| Role | Email | Password | Access / Features |
| :--- | :--- | :--- | :--- |
| **Admin** | `admin@craft.com` | `admin123` | View all users, monitor orders, update delivery statuses |
| **Artisan** | Register a new Artisan account | min. 8 chars | Upload handmade crafts, set prices, delete products |
| **Customer** | Register a new Customer account | min. 8 chars | Browse crafts, search & filter, add to cart, checkout |

---

## 🌟 Key Features

1. **Role-Based Portals**:
   - **Customer Portal**: Browse products, search by keyword, filter by categories (Pottery, Jewellery, Wood Crafts, Bamboo Crafts, Paintings), add items to cart, enter address, place orders, view order history.
   - **Artisan Portal**: Dedicated dashboard to upload products with name, description, category, price (₹), and image URL, plus inventory management.
   - **Admin Portal**: Overview metrics (Total Users, Products, Orders) and delivery status updates (*Pending*, *Confirmed*, *Shipped*, *Delivered*, *Cancelled*).
2. **Secure Authentication**:
   - Password hashing using Werkzeug `generate_password_hash` & `check_password_hash`.
   - Role protection decorators (`@login_required`, `@role_required`).
3. **Responsive Artisanal Design**:
   - Warm handcrafted earth-tone palette (`#70452e`, `#faf6ef`, `#b77b4d`).
   - Mobile and desktop responsive layouts.
   - Flash notifications and client-side confirmation alerts.
