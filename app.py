
from flask import Flask, render_template, request, redirect, url_for, session, send_file
import sqlite3
import os
import json
import pandas as pd

app = Flask(__name__)
app.secret_key = "alevel-secret-key"

# -------------------------
# DATABASE SETUP
# -------------------------
# The database stores all user account information (name, email, username, password etc.)

def get_db():
    """Opens a connection to our database file. Returns the connection object."""
    return sqlite3.connect("database.db")


def init_db():
    """Creates the users table if it doesn't already exist. Runs when app starts."""
    conn = get_db()
    cursor = conn.cursor()  # Cursor is used to execute SQL commands

    # CREATE TABLE IF NOT EXISTS means it only creates the table the first time
    # UNIQUE on username means no two users can have the same username
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            email TEXT,
            dob TEXT,
            address TEXT,
            username TEXT UNIQUE,
            password TEXT
        )
    """)

    conn.commit()  # commit() saves the changes to the database
    conn.close()   # always close the connection when done


# Run init_db when the app loads - this creates the table on first run
init_db()


# -------------------------
# ML MODEL
# -------------------------
MODEL_PATH = os.path.join(os.path.dirname(__file__), "model.joblib")
CONFIG_PATH = os.path.join(os.path.dirname(__file__), "ml_config.json")

_model = None
_ml_config = None


def load_model():
    """Load the trained model and config at startup."""
    global _model, _ml_config
    if os.path.exists(MODEL_PATH) and os.path.exists(CONFIG_PATH):
        import joblib
        _model = joblib.load(MODEL_PATH)
        with open(CONFIG_PATH) as f:
            _ml_config = json.load(f)
    else:
        _model = None
        _ml_config = None


load_model()


# -------------------------
# HELPER FUNCTION
# -------------------------
def logged_in():
    """Checks if a user is currently logged in by looking for username in session.
    Returns True if logged in, False otherwise."""
    return "username" in session


# -------------------------
# ROUTES (URL HANDLERS)
# -------------------------
# Each @app.route tells Flask what URL path triggers which function
# When a user visits a URL, Flask runs the function below it


@app.route("/")
def home():
    if not logged_in():
        return redirect(url_for("signup"))  # Not logged in it will send send to signup page
    return redirect(url_for("predict"))    # Logged in will send to predict page


@app.route("/signup", methods=["GET", "POST"])
def signup():
    error = None

    # request.method tells us if user is loading the page (GET) or submitting form (POST)
    if request.method == "POST":
        # Get the data the user typed into the form
        name = request.form["name"]
        email = request.form["email"]
        dob = request.form["dob"]
        address = request.form["address"]
        username = request.form["username"]
        password = request.form["password"]

        # Validate password length - must be at least 8 characters
        if len(password) < 8:
            error = "Password must be at least 8 characters long"
            return render_template("signup.html", error=error)

        conn = get_db()
        cursor = conn.cursor()

        # Check if username already exists. The ? prevents SQL injection (security)
        cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
        if cursor.fetchone():  # fetchone() returns a row if found, None if not
            error = "Username already exists"
            conn.close()
            return render_template("signup.html", error=error)

        # Username is free - add the new user to the database
        cursor.execute("""
            INSERT INTO users (name, email, dob, address, username, password)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (name, email, dob, address, username, password))

        conn.commit()
        conn.close()

        # Redirect to success page and pass the name in the URL (e.g. /success?name=John)
        return redirect(url_for("success", name=name))

    # If GET request (or not POST), just show the signup form
    return render_template("signup.html", error=error)


@app.route("/view-users")
def view_users():
    """Display all users in the database for testing."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, email, dob, address, username FROM users")
    users = cursor.fetchall()
    conn.close()
    return render_template("view_users.html", users=users)


@app.route("/success")
def success():
    # request.args.get gets the name from the URL. "there" is default if missing
    name = request.args.get("name", "there")
    return render_template("success.html", name=name)


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None

    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = get_db()
        cursor = conn.cursor()
        # Check if username AND password match a user in the database
        cursor.execute(
            "SELECT name FROM users WHERE username = ? AND password = ?",
            (username, password)
        )
        user = cursor.fetchone()
        conn.close()

        if user is None:
            error = "Incorrect username or password"
            return render_template("login.html", error=error)

        # login successful - save user info in session so they stay logged in
        session["username"] = username
        session["name"] = user[0]  # user[0] is the name from the SELECT query

        return redirect(url_for("predict"))

    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/predict", methods=["GET", "POST"])
def predict():
    if not logged_in():
        return redirect(url_for("login"))

    prediction = None
    error = None

    if request.method == "POST":
        property_type = request.form.get("property_type", "").strip()
        new_build = request.form.get("new_build", "").strip().upper()
        freehold = request.form.get("freehold", "").strip().upper()
        county = request.form.get("county", "").strip()
        year_str = request.form.get("year", "").strip()

        # Validation
        if not property_type:
            error = "Please select a property type."
        elif not new_build or new_build not in ("Y", "N"):
            error = "Please select whether the property is a new build (Yes/No)."
        elif not freehold or freehold not in ("F", "L"):
            error = "Please select tenure (Freehold or Leasehold)."
        elif not county:
            error = "Please enter the county."
        elif not year_str:
            error = "Please enter the year (e.g. 2024)."
        else:
            try:
                year = int(year_str)
                if year < 2015 or year > 2030:
                    error = "Year must be between 2015 and 2030."
            except ValueError:
                error = "Year must be a valid number."

        if error:
            return render_template(
                "predict.html",
                name=session.get("name"),
                config=_ml_config,
                model_ready=bool(_model),
                prediction=None,
                error=error,
            )

        if _model is None:
            error = "Model not loaded. Run train.py first to create model.joblib."
        else:
            # Build DataFrame with same columns as training
            X = pd.DataFrame([{
                "property_type": property_type,
                "new_build": new_build,
                "freehold": freehold,
                "county": county,
                "year": year,
            }])
            pred_price = _model.predict(X)[0]

            # Optional extra fields (not used by model; for display/PDF)
            postcode = request.form.get("postcode", "").strip()
            initial_price = request.form.get("initial_price", "").strip()
            years_for_prediction = request.form.get("years_for_prediction", "").strip()
            property_name = request.form.get("property_name", "").strip()
            address = request.form.get("address", "").strip()
            bedrooms = request.form.get("bedrooms", "").strip()
            bathrooms = request.form.get("bathrooms", "").strip()

            prediction = {
                "price": int(round(pred_price)),
                "property_type": property_type,
                "new_build": new_build,
                "freehold": freehold,
                "county": county,
                "year": year,
                "postcode": postcode,
                "initial_price": initial_price,
                "years_for_prediction": years_for_prediction,
                "property_name": property_name,
                "address": address,
                "bedrooms": bedrooms,
                "bathrooms": bathrooms,
            }

    return render_template(
        "predict.html",
        name=session.get("name"),
        config=_ml_config,
        model_ready=bool(_model),
        prediction=prediction,
        error=error,
    )


@app.route("/download_prediction_pdf")
def download_prediction_pdf():
    """Generate a simple PDF with the last prediction (inputs + predicted price)."""
    if not logged_in():
        return redirect(url_for("login"))
    # Pass prediction via session or query params - for now we redirect if no recent prediction
    # In a fuller implementation, store last prediction in session
    from io import BytesIO
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas
    except ImportError:
        return "ReportLab not installed. Add 'reportlab' to requirements.txt and run pip install.", 500

    pred = request.args.get("price")
    county = request.args.get("county", "")
    prop_type = request.args.get("property_type", "")
    year = request.args.get("year", "")
    postcode = request.args.get("postcode", "")
    initial_price = request.args.get("initial_price", "")
    bedrooms = request.args.get("bedrooms", "")
    bathrooms = request.args.get("bathrooms", "")
    property_name = request.args.get("property_name", "")
    address = request.args.get("address", "")
    years_for_prediction = request.args.get("years_for_prediction", "")

    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=A4)
    p.setFont("Helvetica-Bold", 16)
    p.drawString(50, 800, "PriceMyProperty - Prediction Report")
    p.setFont("Helvetica", 12)
    y = 750
    if pred:
        p.drawString(50, y, f"Predicted price: £{int(float(pred)):,}")
        y -= 30
    if county:
        p.drawString(50, y, f"County: {county}")
        y -= 25
    if prop_type:
        p.drawString(50, y, f"Property type: {prop_type}")
        y -= 25
    if year:
        p.drawString(50, y, f"Year: {year}")
        y -= 25
    if property_name:
        p.drawString(50, y, f"Property name: {property_name[:60]}")
        y -= 25
    if address:
        p.drawString(50, y, f"Address: {address[:60]}")
        y -= 25
    if postcode:
        p.drawString(50, y, f"Postcode: {postcode}")
        y -= 25
    if bedrooms or bathrooms:
        p.drawString(50, y, f"Bedrooms: {bedrooms or '—'}  |  Bathrooms: {bathrooms or '—'}")
        y -= 25
    if initial_price:
        try:
            p.drawString(50, y, f"Original purchase price: £{int(float(initial_price)):,}")
        except (ValueError, TypeError):
            p.drawString(50, y, f"Original purchase price: {initial_price}")
        y -= 25
    if years_for_prediction:
        p.drawString(50, y, f"Years for prediction: {years_for_prediction}")
    p.save()
    buffer.seek(0)
    return send_file(buffer, mimetype="application/pdf", as_attachment=True, download_name="prediction.pdf")


@app.route("/ai-chat")
def ai_chat():
    #AI Chat page - placeholder for future AI chat feature.
    if not logged_in():
        return redirect(url_for("login"))
    return render_template("ai_chat.html", name=session.get("name"))


@app.route("/search", methods=["GET", "POST"])
def search():
    if not logged_in():
        return redirect(url_for("login"))
    if request.method == "POST":
        postcode = request.form.get("postcode")
        min_price = request.form.get("min_price")
        max_price = request.form.get("max_price")
        # API integration will use these values later
    return render_template("search.html", name=session.get("name"))


@app.route("/reset-password", methods=["GET", "POST"])
def reset_password():
    error = None
    success = None

    if request.method == "POST":
        username = request.form.get("username")
        new_password = request.form.get("new_password")

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE username = ?", (username,))
        user = cursor.fetchone()

        if user is None:
            error = "Username not found"
            conn.close()
            return render_template("reset_password.html", error=error)

        # Update the password in the database for this username
        cursor.execute(
            "UPDATE users SET password = ? WHERE username = ?",
            (new_password, username)
        )
        conn.commit()
        conn.close()

        success = "Password updated. You can now log in."
        return render_template("reset_password.html", success=success)

    return render_template("reset_password.html", error=error, success=success)


# -------------------------
# RUN THE APP
# -------------------------
# This only runs when we execute this file directly (python app.py)
# It doesn't run when the file is imported
if __name__ == "__main__":
    app.run(debug=True, port=5001)
