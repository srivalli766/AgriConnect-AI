from decimal import Decimal, InvalidOperation
from flask import Flask, jsonify, session, redirect, url_for, render_template, request
from database import get_db_connection
from config import Config
from backend.routes.auth import auth

# Initialize Flask
app = Flask(
    __name__,
    template_folder="frontend/templates",
    static_folder="frontend/static"
)

# Load configuration
app.config.from_object(Config)

# Ensure sessions have a secret key
if not app.config.get("SECRET_KEY"):
    app.config["SECRET_KEY"] = "development-only-change-this-key"

# Register authentication routes
app.register_blueprint(auth, url_prefix="/auth")


# HOME PAGE
@app.route("/")
def home():
    return redirect(url_for("auth.login"))


# DATABASE TEST
@app.route("/test-db")
def test_db():

    connection = get_db_connection()

    if connection is None:
        return jsonify({
            "status": "error",
            "message": "Database connection failed"
        }), 500

    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT DATABASE() AS database_name")
            result = cursor.fetchone()

        return jsonify({
            "status": "success",
            "message": "MySQL connected successfully!",
            "database": result["database_name"]
        })

    finally:
        connection.close()


# FARMER DASHBOARD
@app.route("/farmer/dashboard")
def farmer_dashboard():

    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    if session.get("role") != "farmer":
        return "Access Denied", 403

    connection = get_db_connection()

    if connection is None:
        return "Database connection failed", 500

    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    u.user_id,
                    u.name,
                    u.email,
                    u.phone,
                    u.preferred_language,
                    fp.location,
                    fp.farming_details
                FROM users u
                LEFT JOIN farmer_profiles fp
                    ON u.user_id = fp.farmer_id
                WHERE u.user_id = %s
                  AND u.role = 'farmer'
            """, (session["user_id"],))

            farmer = cursor.fetchone()

        if farmer is None:
            return "Farmer profile not found", 404

        return render_template(
            "farmer/dashboard.html",
            farmer=farmer
        )

    finally:
        connection.close()


# BUYER DASHBOARD
@app.route("/buyer/dashboard")
def buyer_dashboard():

    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    if session.get("role") != "buyer":
        return "Access Denied", 403

    return """
        <h1>Welcome to AgriConnect AI!</h1>
        <h2>Buyer Dashboard</h2>
        <p>Buyer login successful!</p>
        <a href="/auth/logout">Logout</a>
    """


# ADMIN DASHBOARD
@app.route("/admin/dashboard")
def admin_dashboard():

    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    if session.get("role") != "admin":
        return "Access Denied", 403

    return """
        <h1>Welcome to AgriConnect AI!</h1>
        <h2>Admin Dashboard</h2>
        <a href="/auth/logout">Logout</a>
    """


# FARMER MY PRODUCTS
@app.route("/farmer/my-products")
def farmer_products():

    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    if session.get("role") != "farmer":
        return "Access Denied", 403

    connection = get_db_connection()

    if connection is None:
        return "Database connection failed", 500

    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    product_id,
                    crop_name,
                    description,
                    quantity,
                    unit,
                    quality,
                    harvest_date,
                    expected_price,
                    minimum_price,
                    image_path,
                    status,
                    created_at
                FROM products
                WHERE farmer_id = %s
                ORDER BY created_at DESC
            """, (session["user_id"],))

            products = cursor.fetchall()

        print("Logged-in farmer ID:", session["user_id"])
        print("Products found:", len(products))

        return render_template(
            "farmer/my_products.html",
            products=products
        )

    finally:
        connection.close()


# FARMER EDIT PRODUCT
@app.route("/farmer/edit-product/<int:product_id>", methods=["GET", "POST"])
def edit_product(product_id):

    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    if session.get("role") != "farmer":
        return "Access Denied", 403

    connection = get_db_connection()

    if connection is None:
        return "Database connection failed", 500

    try:
        with connection.cursor() as cursor:

            # Fetch only this farmer's product
            cursor.execute("""
                SELECT *
                FROM products
                WHERE product_id = %s AND farmer_id = %s
            """, (product_id, session["user_id"]))

            product = cursor.fetchone()

            if product is None:
                return "Product not found", 404

            if request.method == "GET":
                return render_template(
                    "farmer/edit_product.html",
                    product=product
                )

            # Read submitted values
            crop_name = request.form.get("crop_name", "").strip()
            description = request.form.get("description", "").strip()
            quantity = request.form.get("quantity", "").strip()
            unit = request.form.get("unit", "").strip()
            quality = request.form.get("quality", "").strip()
            harvest_date = request.form.get("harvest_date", "").strip() or None
            expected_price = request.form.get("expected_price", "").strip() or None
            minimum_price = request.form.get("minimum_price", "").strip() or None

            if not crop_name or not quantity or not unit:
                return "Crop name, quantity and unit are required.", 400

            try:
                quantity = Decimal(quantity)
                expected_price = Decimal(expected_price) if expected_price else None
                minimum_price = Decimal(minimum_price) if minimum_price else None

                if quantity <= 0:
                    return "Quantity must be greater than zero.", 400

                if expected_price is not None and expected_price < 0:
                    return "Expected price cannot be negative.", 400

                if minimum_price is not None and minimum_price < 0:
                    return "Minimum price cannot be negative.", 400

                if (
                    expected_price is not None
                    and minimum_price is not None
                    and minimum_price > expected_price
                ):
                    return "Minimum price cannot exceed expected price.", 400

            except InvalidOperation:
                return "Please enter valid numeric values.", 400

            # Update only the logged-in farmer's product
            cursor.execute("""
                UPDATE products
                SET
                    crop_name = %s,
                    description = %s,
                    quantity = %s,
                    unit = %s,
                    quality = %s,
                    harvest_date = %s,
                    expected_price = %s,
                    minimum_price = %s
                WHERE product_id = %s
                  AND farmer_id = %s
            """, (
                crop_name,
                description or None,
                quantity,
                unit,
                quality or None,
                harvest_date,
                expected_price,
                minimum_price,
                product_id,
                session["user_id"]
            ))

        connection.commit()

        return redirect(url_for("farmer_products"))

    except Exception as error:
        connection.rollback()
        print("Edit product error:", error)
        return "Unable to update product. Check the terminal.", 500

    finally:
        connection.close()



# FARMER DELETE PRODUCT
@app.route("/farmer/delete-product/<int:product_id>", methods=["POST"])
def delete_product(product_id):

    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    if session.get("role") != "farmer":
        return "Access Denied", 403

    connection = get_db_connection()

    if connection is None:
        return "Database connection failed", 500

    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                DELETE FROM products
                WHERE product_id = %s
                  AND farmer_id = %s
            """, (product_id, session["user_id"]))

            deleted_count = cursor.rowcount

        connection.commit()

        if deleted_count == 0:
            return "Product not found or you do not own this product.", 404

        return redirect(url_for("farmer_products"))

    except Exception as error:
        connection.rollback()
        print("Delete product error:", error)
        return "Unable to delete product.", 500

    finally:
        connection.close()

# TEMPORARY ROUTE CHECKER
@app.route("/check-routes")
def check_routes():

    routes = []

    for rule in app.url_map.iter_rules():
        routes.append(str(rule))

    return "<br>".join(routes)


# RUN APPLICATION
if __name__ == "__main__":
    app.run(debug=True)
