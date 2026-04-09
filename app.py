
from flask import Flask, render_template, request, redirect, url_for, session, send_file, jsonify
import sqlite3
import os
import json
import pandas as pd
from urllib.request import urlopen, Request #import tools needed to open a URL and send a web request
from urllib.error import HTTPError #this will allow the program to handle any situations where the API returnns an error

app = Flask(__name__)
app.secret_key = "alevel-secret-key"


# The database stores all user account information (name, email, username, password etc.)

def get_db():

    return sqlite3.connect("database.db")


def init_db():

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

    conn.commit()  #commit() saves the changes to the database
    conn.close()   #always close the connection when done


#Run init_db when the app loads - this creates the table on first run
init_db()



MODEL_PATH = os.path.join(os.path.dirname(__file__), "model.joblib")#creates the path to the trained ML model file
CONFIG_PATH = os.path.join(os.path.dirname(__file__), "ml_config.json")#creates the path to the configuration file that stores ML settings

_model = None
_ml_config = None


#this function will load the trained ML model and config when the web application starts so that it can make predictions
def load_model():
    # this will load the trained model and config at start
    global _model, _ml_config #allows these global variables to be acessed
    if os.path.exists(MODEL_PATH) and os.path.exists(CONFIG_PATH):
        import joblib #imports joblib which is used to load the saved ML model
        _model = joblib.load(MODEL_PATH) #loads the trained model from the file path
        with open(CONFIG_PATH) as f: #opens the config file which stores extra ML settings like feature names
            _ml_config = json.load(f) #converts the json file into python dictionary
    else:
        _model = None #if the files dont exist then the model cannot be loaded so both variables are set to none
        _ml_config = None


load_model()



def logged_in():

    return "username" in session


def postcode_exists(postcode): #this function will check if a UK postcode exists using the postcode.io API

    if not postcode or not postcode.strip(): #first checks if postcode is empty as the field is optional
        return True
    pc = postcode.strip().upper().replace(" ", "") #this will clean the postcode entered by the user
    if not pc: #if after cleaning the postcode becomes empty then still treat it as valid as it is optional
        return True
    try:
        url = f"https://api.postcodes.io/postcodes/{pc}" #postcode is added to the end of the url
        req = Request(url, headers={"User-Agent": "PriceMyProperty/1.0"}) #this will identify the application making the request
        with urlopen(req, timeout=5) as resp: #the request will stop after 5 seconds if no response
            data = json.loads(resp.read().decode()) #read the response from the API and convert it from JSON into python
            return data.get("status") == 200 and data.get("result") is not None #API will return status code
    except (HTTPError, Exception): #if the API returns an error the program returns false
        return False


#this function will be used by the AI chat feature to generate a simple response
def generate_ai_reply(user_message):

    #this is a very simple rule based AI reply.
    #i wrote this so the chatbot can answer basic questions about the websit and property prices without needing a real AI model.

    if not user_message:
        return "Please ask me any questions about property prices or this website."

    text = user_message.lower()
    words = text.split()  # split into words so 'hi' inside 'this' does not count as a greeting

    #this is the greeting messages
    if "hello" in words or "hi" in words:
        return "Hello. I am your PriceMyProperty assistant. You can ask me about predictions, properties or anything else related."

    #question about the ML model
    if "model" in text or "machine learning" in text or "algorithm" in text:
        return "This system uses a Random Forest Regression model trained on UK house sales from 2015 to 2024."

    #questions about inputs - user is not sure what to type in the form
    if ("input" in words or "inputs" in words or "fields" in words or "details" in words) and ("not" in words or "sure" in words or "correct" in words or "what" in words or "how" in words):
        return "To get a prediction you must enter property type, whether it is new build, tenure, county and year. Extra fields like postcode and bedrooms are optional."

    #questions about postcode or map
    if "postcode" in text or "map" in text or "location" in text:
        return "When you enter a postcode the site checks it using postcodes.io and shows a marker on the map if it is valid."

    #questions about accuracy
    if "accurate" in text or "reliable" in text or "how good" in text or "correct" in text:
        return "The prediction is only an estimate because house prices change over time. It should be used as a guide, not a guaranteed selling price."

    #questions about pdf
    if "pdf" in text or "report" in text:
        return "After getting a prediction you can click Download PDF to get a PriceMyProperty report with all the details you entered."

    #goodbye messages
    if "bye" in text or "thank you" in text or "thanks" in text:
        return "You are welcome. If you have more property questions you can ask me again."

    #fallback message if nothing matched
    return "I am not sure how to answer that. Try asking about the model, postcode, map, accuracy or the PDF report."


# When a user visits a URL, Flask runs the function below it

@app.route("/")
def home():
    if not logged_in():
        return redirect(url_for("signup"))  #not logged in it will send send to signup page
    return redirect(url_for("predict"))    #logged in will send to predict page


@app.route("/signup", methods=["GET", "POST"])
def signup():
    error = None

    #request.method tells us if user is loading the page (GET) or submitting form (POST)
    if request.method == "POST":
        # Get the data the user typed into the form
        name = request.form["name"]
        email = request.form["email"]
        dob = request.form["dob"]
        address = request.form["address"]
        username = request.form["username"]
        password = request.form["password"]

        #validate password length - must be at least 8 characters
        if len(password) < 8:
            error = "Password must be at least 8 characters long"
            return render_template("signup.html", error=error)

        conn = get_db()
        cursor = conn.cursor()

        #check if username already exists. The ? prevents SQL injection (security)
        cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
        if cursor.fetchone():  #fetchone() returns a row if found, None if not
            error = "Username already exists"
            conn.close()
            return render_template("signup.html", error=error)

        #username is free - add the new user to the database
        cursor.execute("""
            INSERT INTO users (name, email, dob, address, username, password)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (name, email, dob, address, username, password))

        conn.commit()
        conn.close()

        #redirect to success page and pass the name in the URL (e.g. /success?name=John)
        return redirect(url_for("success", name=name))

    #if GET request (or not POST), just show the signup form
    return render_template("signup.html", error=error)


@app.route("/view-users")
def view_users():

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


@app.route("/ai-chat-message", methods=["POST"])
def ai_chat_message():

    #this route handles messages sent from the AI chat page.
    #it receives the user's question as JSON, calls generate_ai_reply
    #and then returns the reply as JSON so JavaScript can display it.

    if not logged_in():
        return jsonify({"reply": "You must be logged in to use the AI chat."}), 401

    data = request.get_json() or {}
    user_message = (data.get("message") or "").strip()

    reply = generate_ai_reply(user_message)
    return jsonify({"reply": reply})


@app.route("/predict", methods=["GET", "POST"])
def predict():
    if not logged_in():
        return redirect(url_for("login"))

    prediction = None
    error = None

    if request.method == "POST": #this checks the form has been submitted
        property_type = request.form.get("property_type", "").strip()#this gets the property type from the form
        #the .strip() removes any spaces the user accidentally enters
        new_build = request.form.get("new_build", "").strip().upper()#gets whether the property is new build
        freehold = request.form.get("freehold", "").strip().upper()#gets whether the property is freehold or leasehold
        county = request.form.get("county", "").strip()#gets the county entered by the user
        year_str = request.form.get("year", "").strip()#gets the year input and this value will later be converted to number for prediction

        #this checks that the user has entered valid inputs before the model runs
        if not property_type:
            error = "Please select a property type." #if the user doesnt select property type, error message is shown
        elif not new_build or new_build not in ("Y", "N"):
            error = "Please select whether the property is a new build (Yes/No)." #checks the user has selected correctly
        elif not freehold or freehold not in ("F", "L"):
            error = "Please select tenure (Freehold or Leasehold)." #checks the tenure type of the property
        elif not county:
            error = "Please enter the county." #checks the user enters county
        elif not year_str:
            error = "Please enter the year (e.g. 2024)." #checks the user enters a year
        else:
            try:
                year = int(year_str) #converts the year from a string to int so ML model can carry out calculation
                if year < 2015 or year > 2030: #checks the year is within a realistic range
                    error = "Year must be between 2015 and 2030."
            except ValueError:
                error = "Year must be a valid number." #if user eneters something that is not number error message is shown

        if error: #if an error was found during validation, the system will stop the prediction process and return user to form
            form = {k: request.form.get(k, "") for k in ["property_type","new_build","freehold","county","year","postcode","initial_price","years_for_prediction","property_name","address","bedrooms","bathrooms"]}
            return render_template(
                "predict.html", #page that contains the form
                name=session.get("name"), #keeps the user logged in
                config=_ml_config, #passes the ML config data to the template
                model_ready=bool(_model), #checks if the ML model has loaded, returns true if model exists and false if it doesnt
                prediction=None,#no prediction is shown because there was an error in the input
                error=error, #sends the error message to the webpage so it can be dispalyed to the user
                form=form, #pass the form data back so the user doesnt have to re enter everything
            )

        if _model is None: #checks if the ML model has been loaded
            error = "Model not loaded. Run train.py first to create model.joblib."
        else:

            postcode = request.form.get("postcode", "").strip()#get the postcode that the user enetered in this form
            if postcode and not postcode_exists(postcode):
                error = "That postcode doesn't exist. Please enter a valid UK postcode." #if postcode not valid show error message
                form = {k: request.form.get(k, "") for k in ["property_type","new_build","freehold","county","year","postcode","initial_price","years_for_prediction","property_name","address","bedrooms","bathrooms"]}
                return render_template(
                    "predict.html",
                    name=session.get("name"),
                    config=_ml_config,
                    model_ready=bool(_model),
                    prediction=None,
                    error=error,
                    form=form, #keeps users data entered to stay
                )

            #creating a dataframe with the same structure as the data used to train the model
            X = pd.DataFrame([{ #the model expects the input features in this format before making a predition
                "property_type": property_type,
                "new_build": new_build,
                "freehold": freehold,
                "county": county,
                "year": year,
            }])
            pred_price = _model.predict(X)[0] #uses the trained model to generate a predicted price - [0] is used to extract the predicted value

            #optional extra fields (not used by ML model) - postcode already got above when we validated it
            initial_price = request.form.get("initial_price", "").strip() #gets the original purchase price entered by user
            years_for_prediction = request.form.get("years_for_prediction", "").strip() #gets how many years into the future user wants to estimate value
            property_name = request.form.get("property_name", "").strip() #gets the property name entered by user
            address = request.form.get("address", "").strip() #gets property adress entered by user
            bedrooms = request.form.get("bedrooms", "").strip() #gets the number of bedrooms
            bathrooms = request.form.get("bathrooms", "").strip() #gets the number of bathrooms

            prediction = { #stores the prediction and all relevant property information in a dictionary
                "price": int(round(pred_price)), #round() is used to remove decimals and int() converts into a whole number
                "property_type": property_type,
                "new_build": new_build,
                "freehold": freehold,
                "county": county,
                "year": year,
                "postcode": postcode, #additional info entered by the user (not used by the ML model):#
                "initial_price": initial_price,
                "years_for_prediction": years_for_prediction,
                "property_name": property_name,
                "address": address,
                "bedrooms": bedrooms,
                "bathrooms": bathrooms,
            }

    # pass form data back so the inputs keep the values the user entered (no re typing needed)
    form = prediction if prediction else {k: request.form.get(k, "") for k in ["property_type","new_build","freehold","county","year","postcode","initial_price","years_for_prediction","property_name","address","bedrooms","bathrooms"]} if request.method == "POST" else {}
    return render_template(  #return the prediction page and send the required data to the html template
        "predict.html", #this is the html page that displays the prediction form and results
        name=session.get("name"), #keeps the user logged in and personalises the page
        config=_ml_config, #sends the ML configuration data to the template
        model_ready=bool(_model), #returns true if model exists and false if it doesnt
        prediction=prediction, #sends the prediction dictionary to the webpage, this contains the predicted price and property details
        error=error,#sends an eroor message to the user
        form=form, #user doesnt need to re enter data
    )


@app.route("/download_prediction_pdf") #route used to download the prediction as a PDF report
def download_prediction_pdf():

    if not logged_in():#checks if the user is logged in
        return redirect(url_for("login"))#if they are not logged in they are redirected to the login page

    from io import BytesIO #import tools from the reportlab library which will be used to generate the pdf file
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas
    except ImportError:
        return "ReportLab not installed. Add 'reportlab' to requirements.txt and run pip install.", 500

    price = request.args.get("price") #get the predicted price from the request parameters
    county = request.args.get("county", "") #get the county of the property
    prop_type = request.args.get("property_type", "") #get the property type
    year = request.args.get("year", "") #get the year of the property transaction
    postcode = request.args.get("postcode", "") #get the users postcode
    initial_price = request.args.get("initial_price", "") #get the original price of property purchased
    bedrooms = request.args.get("bedrooms", "") #get the number of bedrooms
    bathrooms = request.args.get("bathrooms", "") #get the number of bathrooms
    property_name = request.args.get("property_name", "") #get the property name entered by user
    address = request.args.get("address", "") #get users adress
    years_for_prediction = request.args.get("years_for_prediction", "") #get how many years into the future the prediction is for

    #this will create a blank PDF in memory
    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=A4)

    #this will create the title on the PDF report
    p.setFont("Helvetica-Bold", 16)
    p.drawString(50, 800, "PriceMyProperty - Prediction Report")

    # Use smaller font for the rest of the details
    p.setFont("Helvetica", 12)
    y = 750  # y position on the page - I decrease it each time I add a line

    #add each piece of info to the PDF only if it was provided
    if price: #if a predicted price exists, add it to the PDF
        p.drawString(50, y, f"Predicted price: £{int(float(price)):,}") #this will display the predicted price in a clear format
        y -= 30 #this will move the text position so lines dont overlap
    if county: #if the county was entered, display it in the PDF report
        p.drawString(50, y, f"County: {county}")#this will display the county in a clear format
        y -= 25 #this will move the text position so lines dont overlap
    if prop_type: #if a property type was selected add it to the pdf
        p.drawString(50, y, f"Property type: {prop_type}") #this will display the property in a clear format
        y -= 25 #this will move the text position so lines dont overlap
    if year: #if the year purchased was provided, add it to pdf
        p.drawString(50, y, f"Year: {year}") #this will display the year in a clear format
        y -= 25 #this will move the text position so lines dont overlap
    if property_name: #if the property name was entered, add it to the pdf (limited to 60 characters)
        p.drawString(50, y, f"Property name: {property_name[:60]}") #this will display the property name in a clear format
        y -= 25 #this will move the text position so lines dont overlap
    if address: #if the adress was entered, add it to the pdf
        p.drawString(50, y, f"Address: {address[:60]}") #this will display the adress in a clear format
        y -= 25 #this will move the text position so lines dont overlap
    if postcode: #if postcode was entered add to pdf
        p.drawString(50, y, f"Postcode: {postcode}") #this will display the postcode price in a clear format
        y -= 25 #this will move the text position so lines dont overlap
    if bedrooms or bathrooms: #if bathrooms and bedrooms were entered display together on pdf
        p.drawString(50, y, f"Bedrooms: {bedrooms or '—'}  |  Bathrooms: {bathrooms or '—'}")
        y -= 25 #this will move the text position so lines dont overlap
    if initial_price: #display original purchase price
        try:
            p.drawString(50, y, f"Original purchase price: £{int(float(initial_price)):,}")
        except (ValueError, TypeError):
            p.drawString(50, y, f"Original purchase price: {initial_price}")
        y -= 25 #this will move the text position so lines dont overlap
    if years_for_prediction: #if the number of years for prediction was entered include in pdf
        p.drawString(50, y, f"Years for prediction: {years_for_prediction}")

    p.save() #finalises the pdf and saves all the content that has been written to it
    buffer.seek(0) #moves the file pointer back to the start of the pdf so it can bbe read and downloaded correctly
    return send_file(buffer, mimetype="application/pdf", as_attachment=True, download_name="prediction.pdf")
    #sends the generated pdf file to the user and downloads as 'prediction.pdf'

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

        #update the password in the database for this username
        cursor.execute(
            "UPDATE users SET password = ? WHERE username = ?",
            (new_password, username)
        )
        conn.commit()
        conn.close()

        success = "Password updated. You can now log in."
        return render_template("reset_password.html", success=success)

    return render_template("reset_password.html", error=error, success=success)



if __name__ == "__main__":
    app.run(debug=True, port=5001)



