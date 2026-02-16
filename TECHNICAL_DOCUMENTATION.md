# PriceMyProperty – Technical Documentation

A beginner-friendly guide to understanding the PriceMyProperty house price prediction web application.

---

## Table of Contents
1. [Overview](#1-overview)
2. [Project Structure](#2-project-structure)
3. [How to Run the App](#3-how-to-run-the-app)
4. [Python & Flask (app.py)](#4-python--flask-apppy)
5. [Database (SQLite)](#5-database-sqlite)
6. [HTML Templates](#6-html-templates)
7. [CSS Stylesheets](#7-css-stylesheets)
8. [User Flow & Routes](#8-user-flow--routes)
9. [Glossary](#9-glossary)
10. [Recent Changes Log](#10-recent-changes-log)

---

## 1. Overview

**PriceMyProperty** is a web application built with:
- **Python** – the programming language
- **Flask** – a web framework that handles URLs, pages, and logic
- **SQLite** – a database that stores user accounts
- **HTML** – the structure of each webpage
- **CSS** – the styling (colours, layout, fonts)

The app allows users to sign up, log in, and access pages for property price prediction, property search, and AI chat.

---

## 2. Project Structure

```
pythonProject2/
├── app.py              # Main Python file – all logic and routes
├── database.db         # SQLite database (stores users)
├── main.py             # Empty file (not used)
├── .env                # API keys (for future use)
├── static/             # CSS and image files
│   ├── signup.css
│   ├── login.css
│   ├── predict.css
│   ├── reset_password.css
│   ├── success.css
│   ├── search.css
│   ├── view_users.css
│   ├── logo.png
│   └── centre_logo.png
├── templates/          # HTML page templates
│   ├── signup.html
│   ├── login.html
│   ├── success.html
│   ├── predict.html
│   ├── search.html
│   ├── ai_chat.html
│   ├── reset_password.html
│   └── view_users.html
└── venv/               # Virtual environment (Python packages)
```

**What each folder does:**
- **`static/`** – Files that don't change (CSS, images). The browser loads these directly.
- **`templates/`** – HTML files that Flask fills with data (e.g. the user's name) before sending to the browser.
- **`venv/`** – Isolated Python environment with Flask and other packages installed.

---

## 3. How to Run the App

1. Open a terminal in the project folder.
2. Activate the virtual environment:
   ```bash
   source venv/bin/activate   # Mac/Linux
   # or: venv\Scripts\activate   (Windows)
   ```
3. Run the app:
   ```bash
   python app.py
   ```
4. Open your browser and go to: **http://127.0.0.1:5001**

---

## 4. Python & Flask (app.py)

### 4.1 Imports

```python
from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
```

| Import | Purpose |
|--------|---------|
| `Flask` | Creates the web application |
| `render_template` | Sends an HTML file to the browser with data filled in |
| `request` | Reads form data (e.g. username, password) sent by the user |
| `redirect` | Sends the user to a different URL |
| `url_for` | Generates URLs from function names (e.g. `url_for('login')` → `/login`) |
| `session` | Stores data for the logged-in user (persists across page loads) |
| `sqlite3` | Connects to the SQLite database |

---

### 4.2 App Setup

```python
app = Flask(__name__)
app.secret_key = "alevel-secret-key"
```

- **`Flask(__name__)`** – Creates the Flask app. `__name__` tells Flask where to find templates and static files.
- **`secret_key`** – Required for sessions. It encrypts session data so users can't tamper with it.

---

### 4.3 Database Functions

#### `get_db()`
```python
def get_db():
    return sqlite3.connect("database.db")
```
- **Purpose:** Opens a connection to `database.db`.
- **Returns:** A connection object used to run SQL commands.

#### `init_db()`
```python
def init_db():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""CREATE TABLE IF NOT EXISTS users (...)""")
    conn.commit()
    conn.close()
```
- **Purpose:** Creates the `users` table if it doesn't exist.
- **`cursor`** – Object used to execute SQL (e.g. INSERT, SELECT).
- **`commit()`** – Saves changes to the database.
- **`close()`** – Closes the connection.

---

### 4.4 Helper Function

#### `logged_in()`
```python
def logged_in():
    return "username" in session
```
- **Purpose:** Checks if the user is logged in.
- **Returns:** `True` if `username` is stored in the session, otherwise `False`.

---

### 4.5 Routes (URL Handlers)

A **route** is a URL path (e.g. `/login`) and the function that runs when the user visits it.

#### Home `/`
```python
@app.route("/")
def home():
    if not logged_in():
        return redirect(url_for("signup"))
    return redirect(url_for("predict"))
```
- **What it does:** When someone visits the root URL (`/`):
  - If not logged in → redirect to signup.
  - If logged in → redirect to the predict page.

#### Sign Up `/signup`
```python
@app.route("/signup", methods=["GET", "POST"])
def signup():
```
- **`methods=["GET", "POST"]`** – Handles both:
  - **GET** – User opens the page (shows the form).
  - **POST** – User submits the form (processes the data).

**When POST:**
1. Read form data: `name`, `email`, `dob`, `address`, `username`, `password`.
2. **Password validation:** If `len(password) < 8`, show error "Password must be at least 8 characters long" and re-render signup form.
3. Check if username already exists in the database.
4. If exists → show error "Username already exists".
5. If not → INSERT new user, then redirect to success page with the user's name.

#### View Users `/view-users`
```python
@app.route("/view-users")
def view_users():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, email, dob, address, username FROM users")
    users = cursor.fetchall()
    conn.close()
    return render_template("view_users.html", users=users)
```
- **Purpose:** Displays all user accounts in the database. Accessible from signup, success, and login pages. Used to confirm new accounts are added and usernames are unique.
- **Note:** Password is not selected for security.

#### Success `/success`
```python
@app.route("/success")
def success():
    name = request.args.get("name", "there")
    return render_template("success.html", name=name)
```
- **`request.args.get("name", "there")`** – Gets `name` from the URL (e.g. `/success?name=John`). If missing, uses `"there"`.
- **`render_template(...)`** – Sends `success.html` to the browser with `name` available as `{{ name }}`.

#### Login `/login`
```python
@app.route("/login", methods=["GET", "POST"])
def login():
```
**When POST:**
1. Read `username` and `password` from the form.
2. Query the database: find user where username AND password match.
3. If no match → show "Incorrect username or password".
4. If match → save `username` and `name` in the session, redirect to predict page.

#### Logout `/logout`
```python
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))
```
- **`session.clear()`** – Removes all session data (logs the user out).
- Redirects to the login page.

#### Predict `/predict`
```python
@app.route("/predict", methods=["GET", "POST"])
def predict():
    if not logged_in():
        return redirect(url_for("login"))
    results = None
    if request.method == "POST":
        postcode = request.form.get("postcode")
        price = request.form.get("price")
        property_type = request.form.get("property_type")
        county = request.form.get("county")
        years_for_prediction = request.form.get("years_for_prediction")
        property_name = request.form.get("property_name")
        address = request.form.get("address")
        bedrooms = request.form.get("bedrooms")
        bathrooms = request.form.get("bathrooms")
        form_data = {...}
        results = [form_data]
    return render_template("predict.html", name=session.get("name"), results=results)
```
- **Protected route:** If not logged in, redirect to login.
- **`methods=["GET", "POST"]`** – Handles both page load and form submission.
- **When POST:** Reads all form fields with `request.form.get()`, stores in `form_data` dict, passes as `results` to template (displays in "Saved input (for testing)").
- Renders the Filter & Search page.

#### AI Chat `/ai-chat`
```python
@app.route("/ai-chat")
def ai_chat():
    if not logged_in():
        return redirect(url_for("login"))
    return render_template("ai_chat.html", name=session.get("name"))
```
- Same pattern as predict: requires login, then shows the AI chat page.

#### Search `/search`
```python
@app.route("/search", methods=["GET", "POST"])
def search():
```
- **Protected route:** Requires login.
- **When POST:** Reads postcode, min_price, max_price from form. API integration will use these later.
- **When GET:** Shows search form with postcode and min/max price inputs.

#### Reset Password `/reset-password`
```python
@app.route("/reset-password", methods=["GET", "POST"])
def reset_password():
```
**When POST:**
1. Read `username` and `new_password` from the form.
2. Check if the username exists.
3. If not → show "Username not found".
4. If yes → UPDATE the user's password in the database, show success message.

---

## 5. Database (SQLite)

### 5.1 Table: `users`

| Column     | Type    | Description                          |
|------------|---------|--------------------------------------|
| id         | INTEGER | Primary key (auto-increment)         |
| name       | TEXT    | User's full name                     |
| email      | TEXT    | Email address                        |
| dob        | TEXT    | Date of birth                        |
| address    | TEXT    | Physical address                     |
| username   | TEXT    | Unique login name                    |
| password   | TEXT    | Password (stored as plain text)      |

### 5.2 SQL Commands Used

- **`SELECT`** – Read data (e.g. check if username exists, get user for login, fetch all users for view_users page).
- **`INSERT`** – Add new row (e.g. new user on signup).
- **`UPDATE`** – Change existing row (e.g. reset password).

---

## 6. HTML Templates

Templates use **Jinja2** – a templating language that lets you insert Python variables into HTML.

### 6.1 Basic Structure of an HTML Page

```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>Page Title</title>
  <link rel="stylesheet" href="{{ url_for('static', filename='style.css') }}">
</head>
<body>
  <!-- Page content -->
</body>
</html>
```

| Element | Purpose |
|---------|---------|
| `<!DOCTYPE html>` | Tells the browser this is HTML5 |
| `<html lang="en">` | Root element; `lang` helps screen readers |
| `<head>` | Metadata (title, styles, scripts) – not visible |
| `<link rel="stylesheet" href="...">` | Links to a CSS file for styling |
| `{{ url_for(...) }}` | Jinja2: generates the correct URL for the CSS file |
| `<body>` | Visible content of the page |

### 6.2 Jinja2 Syntax

| Syntax | Example | Purpose |
|--------|---------|---------|
| `{{ variable }}` | `{{ name }}` | Outputs a variable (e.g. user's name) |
| `{{ variable[index] }}` | `{{ user[0] }}` | Outputs item at index (e.g. first column of a row) |
| `{% if condition %}` | `{% if error %}` | Conditional block – only shows content if true |
| `{% endif %}` | | Ends an `if` block |
| `{% for item in list %}` | `{% for user in users %}` | Loop over a list |
| `{% endfor %}` | | Ends a `for` loop |

**Example from login.html:**
```html
{% if error %}
  <div class="error">{{ error }}</div>
{% endif %}
```
- If `error` has a value, the error message is shown. Otherwise, nothing is displayed.

### 6.3 HTML Form Basics

```html
<form method="POST" action="{{ url_for('login') }}">
  <input type="text" name="username" placeholder="Username" required>
  <input type="password" name="password" placeholder="Password" required>
  <button type="submit">Login</button>
</form>
```

| Attribute | Purpose |
|-----------|---------|
| `method="POST"` | Sends form data to the server (not visible in URL) |
| `action="..."` | URL where the form is sent |
| `name="username"` | Name used to read the value in Python: `request.form["username"]` |
| `placeholder="..."` | Grey hint text inside the input |
| `required` | Browser won't submit until the field is filled |

### 6.4 Template Reference

| Template | Purpose |
|----------|---------|
| `signup.html` | Sign-up form (name, email, DOB, address, username, password) |
| `login.html` | Login form (username, password) + View database link |
| `success.html` | "Welcome, [name]! Your account has been created." + Go to Login + View database |
| `predict.html` | Filter & Search page with property filters and details |
| `search.html` | Houses on Market – search form (postcode, min price, max price) |
| `ai_chat.html` | AI Chat placeholder |
| `reset_password.html` | Reset password form (username, new password) |
| `view_users.html` | Table of all users in database (ID, name, email, DOB, address, username) |

---

## 7. CSS Stylesheets

CSS controls how the page looks: colours, spacing, layout, fonts.

### 7.1 CSS Basics

```css
.selector {
  property: value;
}
```

- **Selector** – Targets HTML elements (e.g. `.top-bar` targets elements with `class="top-bar"`).
- **Property** – What to change (e.g. `color`, `background-color`, `padding`).
- **Value** – The new value (e.g. `white`, `#102E50`, `20px`).

### 7.2 Common Properties

| Property | Purpose | Example |
|----------|---------|---------|
| `background-color` | Background colour | `#102E50` (dark blue) |
| `color` | Text colour | `white` |
| `padding` | Space inside an element | `20px` |
| `margin` | Space outside an element | `10px 0` |
| `border-radius` | Rounded corners | `8px` |
| `display: flex` | Flexbox layout (arranges children in a row or column) | |
| `justify-content: center` | Centres content horizontally (in flex) | |
| `align-items: center` | Centres content vertically (in flex) | |

### 7.3 signup.css

| Class | Purpose |
|-------|---------|
| `.top-bar` | Dark blue header bar (60px height) |
| `.form-panel` | Left half – white background, form area |
| `.brand-panel` | Right half – grey-blue branding area |
| `.form-box` | White form container with max-width |
| `.form-box input` | Styled text inputs (padding, border, focus colour) |
| `.form-box button` | Blue submit button |
| `@media (max-width: 768px)` | Responsive: stacks form and brand vertically on small screens |

### 7.4 login.css

| Class | Purpose |
|-------|---------|
| `.login-page` | Full-height area, light grey, centres the form |
| `.login-box` | White card with shadow, 350px wide |
| `.login-box input` | Styled inputs |
| `.login-box button` | Blue login button |
| `.forgot a` | "Forgot your password?" link styling |

### 7.5 predict.css

| Class | Purpose |
|-------|---------|
| `.top-bar` | Header with logo and nav buttons |
| `.top-nav` | Container for Predict, Search, AI chat, Logout |
| `.nav-btn` | Blue navigation buttons |
| `.layout` | Flexbox row for the three panels |
| `.panel` | White cards for Filters, Details, Map/Results |
| `.panel-wide` | Middle panel slightly wider |
| `.form` | Vertical stack for form fields |
| `.map-box` | Placeholder area for map |
| `.prediction` | Area for property prediction display |
| `@media (max-width: 950px)` | Stacks panels vertically on mobile |

### 7.6 reset_password.css

| Class | Purpose |
|-------|---------|
| `.page` | Centres the form card |
| `.card` | White card with shadow |
| `.card .error` | Red error text |
| `.card .success` | Green success text |
| `.back-link a` | "Back to login" link styling |

### 7.7 success.css

| Class | Purpose |
|-------|---------|
| `.container` | White card, centred, with shadow |
| `.btn` | Blue "Go to Login" and "View database" buttons |

### 7.8 view_users.css

| Class | Purpose |
|-------|---------|
| `.top-bar` | Dark blue header with nav (Login, Sign up) |
| `.page` | Main content container, max-width 900px |
| `.intro` | Intro text explaining the database view |
| `table`, `thead`, `tbody` | Table styling for user data |
| `th`, `td` | Table header and cell styling |
| `.back-link` | Links to Sign up, Login, Home |

### 7.9 Colour Palette

| Colour | Hex Code | Usage |
|--------|----------|-------|
| Dark blue (header) | `#102E50` | Header bars, branding panel |
| Grey-blue | `#1a3a5c` | Signup right panel |
| Blue (buttons) | `#427D9D` | Buttons, links |
| Blue hover | `#356682` | Button hover state |
| Light grey | `#f5f5f5` | Page backgrounds |
| White | `#ffffff` | Form panels, cards |
| Error red | `#c00` | Error messages |
| Success green | `#0a0` | Success messages |

---

## 8. User Flow & Routes

```
User visits / 
    │
    ├─ Not logged in? → /signup
    │       │
    │       └─ After signup → /success?name=...
    │               │
    │               ├─ "Go to Login" → /login
    │               └─ "View database" → /view-users
    │
    └─ Logged in? → /predict (Filter & Search)

/view-users – accessible from signup, success, login

/login
    ├─ Submit form → Check database
    │       ├─ Invalid → Show error
    │       └─ Valid → Save session → /predict
    ├─ "Forgot password?" → /reset-password
    └─ "View database (all accounts)" → /view-users

From /predict, /search, /ai-chat:
    ├─ Predict → /predict
    ├─ Search → /search
    ├─ AI chat → /ai-chat
    └─ Logout → /logout → /login
```

---

## 9. Glossary

| Term | Definition |
|------|------------|
| **Route** | A URL path and the Python function that handles it |
| **Template** | HTML file with placeholders (e.g. `{{ name }}`) filled by Flask |
| **Session** | Data stored on the server for the current user (e.g. username after login) |
| **GET** | Request to load a page (e.g. opening a form) |
| **POST** | Request to send form data (e.g. submitting login) |
| **Redirect** | Sending the user to a different URL |
| **Cursor** | Object used to run SQL commands on a database |
| **Commit** | Saving changes to the database |
| **Flexbox** | CSS layout that arranges elements in rows or columns |
| **Selector** | Part of CSS that targets which elements to style |
| **Placeholder** | Grey hint text inside an input field |
| **Cache busting** | Adding `?v=2` to CSS URL so the browser loads the new file |
| **fetchall()** | Returns all rows from a SQL SELECT as a list of tuples |

---

## 10. Recent Changes Log

| Date | Change | Files |
|------|--------|-------|
| — | Password validation: minimum 8 characters on signup | app.py (lines 85–88) |
| — | View Users page: displays all accounts in database | app.py (lines 115–124), view_users.html, view_users.css |
| — | View Users: accessible from signup, success, login pages | app.py, signup.html, success.html, login.html |
| — | Predict route: POST handling for form submission, passes results to template | app.py (lines 171–206) |
| — | Search page: added postcode, min price, max price inputs | search.html, app.py |

---

*Document created for A-Level students and beginners. For questions or updates, refer to the codebase and this document together.*
