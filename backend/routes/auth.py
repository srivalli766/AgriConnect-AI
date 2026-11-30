
from flask import (
    Blueprint, render_template, request,
    redirect, url_for, session, flash
)
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)
from database import get_db_connection

auth = Blueprint("auth", __name__)


# FARMER REGISTRATION
@auth.route("/register/farmer", methods=["GET", "POST"])
def farmer_register():

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")
        location = request.form.get("location", "").strip()

        if not all([name, email, phone, password]):
            flash("Please fill in all required fields.", "danger")
            return redirect(url_for("auth.farmer_register"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.", "danger")
            return redirect(url_for("auth.farmer_register"))

        connection = get_db_connection()

        if connection is None:
            flash("Database connection failed.", "danger")
            return redirect(url_for("auth.farmer_register"))

        try:
            with connection.cursor() as cursor:
                hashed_password = generate_password_hash(password)

                cursor.execute("""
                    INSERT INTO users
                    (name, email, phone, password_hash, role)
                    VALUES (%s, %s, %s, %s, 'farmer')
                """, (name, email, phone, hashed_password))

                farmer_id = cursor.lastrowid

                cursor.execute("""
                    INSERT INTO farmer_profiles
                    (farmer_id, location)
                    VALUES (%s, %s)
                """, (farmer_id, location))

                cursor.execute("""
                    INSERT INTO rewards (farmer_id, points)
                    VALUES (%s, 0)
                """, (farmer_id,))

            connection.commit()
            flash("Farmer registration successful! Please login.", "success")
            return redirect(url_for("auth.login"))

        except Exception as error:
            connection.rollback()
            print("Farmer registration error:", error)
            flash("Registration failed. Email or phone may already exist.", "danger")

        finally:
            connection.close()

    return render_template("auth/farmer_register.html")


# BUYER REGISTRATION
@auth.route("/register/buyer", methods=["GET", "POST"])
def buyer_register():

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")
        business_name = request.form.get("business_name", "").strip()
        location = request.form.get("location", "").strip()

        if not all([name, email, phone, password]):
            flash("Please fill in all required fields.", "danger")
            return redirect(url_for("auth.buyer_register"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.", "danger")
            return redirect(url_for("auth.buyer_register"))

        connection = get_db_connection()

        if connection is None:
            flash("Database connection failed.", "danger")
            return redirect(url_for("auth.buyer_register"))

        try:
            with connection.cursor() as cursor:
                hashed_password = generate_password_hash(password)

                cursor.execute("""
                    INSERT INTO users
                    (name, email, phone, password_hash, role)
                    VALUES (%s, %s, %s, %s, 'buyer')
                """, (name, email, phone, hashed_password))

                buyer_id = cursor.lastrowid

                cursor.execute("""
                    INSERT INTO buyer_profiles
                    (buyer_id, business_name, location)
                    VALUES (%s, %s, %s)
                """, (buyer_id, business_name, location))

                cursor.execute("""
                    INSERT INTO wallets (buyer_id, balance)
                    VALUES (%s, 0.00)
                """, (buyer_id,))

            connection.commit()
            flash("Buyer registration successful! Please login.", "success")
            return redirect(url_for("auth.login"))

        except Exception as error:
            connection.rollback()
            print("Buyer registration error:", error)
            flash("Registration failed. Email or phone may already exist.", "danger")

        finally:
            connection.close()

    return render_template("auth/buyer_register.html")


# LOGIN FOR FARMER, BUYER AND ADMIN
@auth.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        connection = get_db_connection()

        if connection is None:
            flash("Database connection failed.", "danger")
            return redirect(url_for("auth.login"))

        try:
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT user_id, name, email, password_hash, role
                    FROM users
                    WHERE email = %s
                """, (email,))

                user = cursor.fetchone()

            if user and check_password_hash(user["password_hash"], password):

                session.clear()
                session["user_id"] = user["user_id"]
                session["name"] = user["name"]
                session["role"] = user["role"]

                flash("Welcome, " + user["name"] + "!", "success")

                # Temporary redirects until dashboards are developed
                if user["role"] == "farmer":
                    return redirect("/farmer/dashboard")

                elif user["role"] == "buyer":
                    return redirect("/buyer/dashboard")

                elif user["role"] == "admin":
                    return redirect("/admin/dashboard")

            flash("Invalid email or password.", "danger")

        finally:
            connection.close()

    return render_template("auth/login.html")


# LOGOUT
@auth.route("/logout")
def logout():
    session.clear()
    flash("You have logged out successfully.", "success")
    return redirect(url_for("auth.login"))
