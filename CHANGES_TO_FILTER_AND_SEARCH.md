# Journey to the Filter & Search Page: Changes Made

This document explains how the app evolved from the original iteration (described in your PDF) to the current Filter & Search page, with specific line numbers for app.py, HTML, and CSS.

---

## Overview of the Journey

**From (PDF / earlier iteration):**
- Single centered search form
- `/search` was the main filter page after login
- Form had: address, price, bedrooms, bathrooms, postcode, property_type
- Used `search.css` with `.search-container`
- Form submitted to `/search` route

**To (current Filter & Search page):**
- Three-panel layout: Filters | Enter details | Map/Results
- `/predict` is the main Filter & Search page after login
- Form has additional fields: county, years_for_prediction, property_name
- Uses `predict.html` and `predict.css`
- Form submits to `/predict` route
- `/search` is now a separate "Houses on the Market" page

---

## 1. app.py Changes

### 1.1 Home Route – Redirect destination (Lines 65–68)

**Changed:** After login, users are now redirected to the **predict** page (Filter & Search) instead of the search page.

```python
# Line 67-68
return redirect(url_for("signup"))  # Not logged in
return redirect(url_for("predict"))    # Logged in -> goes to Filter & Search
```

**Why:** The Filter & Search functionality lives on the predict page, not the search page.

---

### 1.2 Login Route – Redirect after successful login (Lines 144–145)

**Changed:** After successful login, redirect to **predict** instead of search.

```python
# Line 144
return redirect(url_for("predict"))
```

---

### 1.3 Predict Route – Filter & Search logic (Lines 155–193)

**Changed:** The predict route now handles both GET and POST and processes the form.

| Line(s) | Change |
|---------|--------|
| **155** | Added `methods=["GET", "POST"]` so the route can receive form submissions |
| **160** | Added `results = None` to store form data when user submits |
| **163–191** | Added POST handling block that: |
| **165–175** | Uses `request.form.get()` to get: postcode, price, property_type, county, years_for_prediction, property_name, address, bedrooms, bathrooms |
| **179–189** | Builds a `form_data` dictionary with all the inputs |
| **190** | Puts `form_data` into `results` list for the template |
| **193** | Passes `results=results` into `render_template()` so "Saved input (for testing)" can display |

**Full block (Lines 155–193):**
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
        form_data = { ... }
        results = [form_data]
    return render_template("predict.html", name=session.get("name"), results=results)
```

---

### 1.4 Search Route – Now separate (Lines 203–208)

**Changed:** The `/search` route no longer has form handling. It simply shows the "Houses on the Market" placeholder.

```python
# Lines 203-208 - Now just shows placeholder, no POST handling
@app.route("/search")
def search():
    if not logged_in():
        return redirect(url_for("login"))
    return render_template("search.html", name=session.get("name"))
```

---

## 2. HTML Changes (predict.html)

### 2.1 Structure change: from single form to three panels

**Before (PDF):** One centered form in `.search-container`.

**After (predict.html):** Three panels inside `.layout`.

---

### 2.2 Top navigation bar (Lines 11–22)

**Added:** Navigation bar with Predict, Search, AI chat, Logout.

| Line(s) | Element | Purpose |
|---------|---------|---------|
| **11–14** | `<nav class="top-bar">` | Dark blue header bar |
| **17–20** | Nav buttons | Links to predict, search, ai_chat, logout |

---

### 2.3 Greeting and title (Lines 25–29)

**Added:**
- **Line 26–28:** `Hello, {{ name }}` – personalised greeting
- **Line 30:** Main heading `Filter & Search`

---

### 2.4 Layout and panels (Lines 31–99)

**Added:** Three-panel layout:

| Line(s) | Element | Purpose |
|---------|---------|---------|
| **31** | `<div class="layout">` | Flex container for the three panels |
| **33–54** | Left panel (Filters) | Postcode, Price, Property type (select), County |
| **56–81** | Middle panel (Enter details) | Years for prediction, Property name, Address, Bedrooms, Bathrooms, Submit button |
| **83–98** | Right panel | Map placeholder and property prediction (£ xxx) |

---

### 2.5 Form structure (Lines 36–80)

**Changed from:** One flat form.

**Changed to:** One form wrapping both left and middle panels:

| Line | Change |
|------|--------|
| **36** | `<form method="POST" action="{{ url_for('predict') }}">` – form posts to `/predict` |
| **37–38** | Postcode input, `name="postcode"` |
| **40–41** | Price input, `name="price"` |
| **44–50** | Property type `<select>`, `name="property_type"`, options: Detached, Semi-detached, Terraced, Flat |
| **52–53** | County input, `name="county"` |
| **60–61** | Years for prediction, `name="years_for_prediction"` |
| **63–64** | Property name, `name="property_name"` |
| **66–67** | Address, `name="address"` |
| **70–71** | Bedrooms, `name="bedrooms"` |
| **74–75** | Bathrooms, `name="bathrooms"` |
| **79** | Submit button |

---

### 2.6 Results display (Lines 101–106)

**Added:** Conditional block to show submitted data:

```html
{% if results and results|length > 0 %}
  <div style="margin-top:20px;">
    <h3>Saved input (for testing)</h3>
    <pre>{{ results[0] }}</pre>
  </div>
{% endif %}
```

This only shows when the user has submitted the form and `results` is passed from app.py.

---

## 3. CSS Changes (predict.css)

### 3.1 File used

**Changed:** Filter & Search page now uses `predict.css` instead of `search.css`.

```html
<!-- Line 6 in predict.html -->
<link rel="stylesheet" href="{{ url_for('static', filename='predict.css') }}">
```

---

### 3.2 Layout changes

| Line(s) | Class | Change |
|---------|-------|--------|
| **80–85** | `.layout` | `display: flex`, `gap: 18px` – arranges the three panels in a row |
| **88–96** | `.panel` | White cards with `flex: 1`, `min-width: 240px` – each panel grows equally |
| **98–100** | `.panel-wide` | `flex: 1.35` – middle panel slightly wider |

---

### 3.3 New styling for Filter & Search

| Line(s) | Class | Purpose |
|---------|-------|---------|
| **66–69** | `.hello h3` | Greeting text styling |
| **72–77** | `.title` | Main heading "Filter & Search" |
| **164–174** | `.map-box` | Map placeholder area |
| **176–179** | `.map-placeholder` | Text inside map area |
| **181–187** | `.prediction` | Prediction panel styling |
| **189–193** | `.pred-title` | "Property prediction" label |
| **195–199** | `.pred-value` | "£ xxx" display |
| **201–205** | `.review-title` | "Enter review for prediction" |
| **207–210** | `.stars` | Star rating area |

---

### 3.4 Responsive layout (Lines 212–219)

**Added:** On screens under 950px, panels stack vertically:

```css
@media (max-width: 950px) {
  .layout {
    flex-direction: column;
  }
  .btn {
    width: 100%;
  }
}
```

---

## 4. Summary Table

| Component | What Changed |
|-----------|--------------|
| **app.py** | Home and login redirect to `predict`; predict route handles GET/POST and form data; search route is a simple placeholder |
| **predict.html** | Three-panel layout, nav bar, extended form, results block |
| **predict.css** | Layout for `.layout`, `.panel`, `.panel-wide`; map and prediction styling; responsive rules |

---

## 5. User Flow (Current)

1. User visits `/` → redirected to signup (if not logged in) or predict (if logged in).
2. After login → redirected to `/predict` (Filter & Search).
3. User fills form and clicks Submit → form POSTs to `/predict`.
4. app.py reads form data, builds `form_data`, passes `results` to the template.
5. predict.html shows the same form plus "Saved input (for testing)" with the submitted values.
