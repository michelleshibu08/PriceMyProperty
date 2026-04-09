# PriceMyProperty Flask App

This project is a Flask web application for:
- user sign up and login
- UK property price prediction
- postcode validation and map support
- PDF report download
- a simple built-in chatbot

## Prerequisites

- Python 3.12 (recommended)
- `pip`
- PyCharm (optional, if you want to run it from IDE)

## 1) Clone or open the project folder

Use this folder:

`/Users/michelleshibu/PycharmProjects/pythonProject2`

## 2) Create and activate a virtual environment

From project root:

```bash
python3 -m venv venv
source venv/bin/activate
```

## 3) Install dependencies

```bash
pip install -r requirements.txt
```

## 4) Run the app

```bash
python app.py
```

The app runs on:

- `http://localhost:5001/`
- `http://127.0.0.1:5001/`

## 5) First use notes

- The SQLite database file is `database.db`.
- The `users` table is created automatically on startup.
- If model files already exist (`model.joblib` and `ml_config.json`), predictions will work immediately.

## Optional: retrain the ML model

If you want to regenerate the model files:

```bash
python train.py
```

Then run the web app again:

```bash
python app.py
```

## Run in PyCharm

1. Open the project in PyCharm.
2. Go to **Settings > Project > Python Interpreter**.
3. Select interpreter:
   - `/Users/michelleshibu/PycharmProjects/pythonProject2/venv/bin/python`
4. Go to **Run > Edit Configurations > app** and set:
   - Script path: `/Users/michelleshibu/PycharmProjects/pythonProject2/app.py`
   - Working directory: `/Users/michelleshibu/PycharmProjects/pythonProject2`
   - Python interpreter: `/Users/michelleshibu/PycharmProjects/pythonProject2/venv/bin/python`

## Troubleshooting

### Error: `ModuleNotFoundError: No module named 'flask'`

Your environment does not have dependencies installed. Run:

```bash
source venv/bin/activate
pip install -r requirements.txt
```

### Error: NumPy/Pandas incompatible architecture (`arm64` vs `x86_64`)

Your `venv` is mixed or corrupted. Recreate it:

```bash
rm -rf venv
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Browser cannot open website

Check:
- app is running in terminal without crashing
- you are using port `5001` (not 5000)
- URL is exactly `http://localhost:5001/`

## Project structure (main files)

- `app.py` - Flask routes and web app logic
- `train.py` - model training script
- `requirements.txt` - Python dependencies
- `templates/` - HTML templates
- `static/` - CSS and static assets
- `database.db` - SQLite user database
- `model.joblib` and `ml_config.json` - trained ML artifacts

