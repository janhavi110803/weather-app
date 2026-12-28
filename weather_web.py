import os
import secrets
from datetime import datetime
import requests
from flask import Flask, request, redirect, render_template_string, session
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(16)

USERNAME = "admin"
PASSWORD_HASH = generate_password_hash(os.environ.get("APP_PASSWORD", "123"))

BASE = """
<!doctype html>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Weather Website</title>
<style>
  body { font-family: 'Segoe UI', Arial, sans-serif; margin: 0; min-height: 100vh;
         text-align: center; color: white;
         background: linear-gradient(135deg, #0f172a, #0369a1); }
  nav { display: flex; flex-wrap: wrap; justify-content: center; gap: 10px;
        padding: 15px; background: rgba(0,0,0,0.4); }
  nav a { color: white; text-decoration: none; padding: 8px 14px; border-radius: 8px; }
  nav a:hover { background: #0284c7; }
  .wrap { padding: 20px 15px; }
  input { padding: 12px; width: 240px; border: none; border-radius: 8px; }
  button { padding: 12px 20px; border: none; border-radius: 8px;
           background: #38bdf8; cursor: pointer; }
  .temp { font-size: 64px; font-weight: bold; }
  .cards { display: flex; flex-wrap: wrap; justify-content: center; gap: 10px; }
  .card { background: rgba(255,255,255,0.15); border-radius: 12px; padding: 14px; width: 100px; }
  a { color: #bae6fd; }
</style>

<nav>
  <a href="/?city={{ city|urlencode }}">🏠 Home</a>
  <a href="/current?city={{ city|urlencode }}">🌡️ Current</a>
  <a href="/forecast?city={{ city|urlencode }}">📅 Forecast</a>
  <a href="/about?city={{ city|urlencode }}">ℹ️ About</a>
  {% if session.logged_in %}
    <a href="/logout">🚪 Logout</a>
  {% else %}
    <a href="/login">🔐 Login</a>
  {% endif %}
</nav>
<div class="wrap">CONTENT</div>
<p><a href="https://open-meteo.com/">Weather data by Open-Meteo</a></p>
"""


def page(content, **data):
    data.setdefault("city", request.args.get("city", "").strip())
    return render_template_string(BASE.replace("CONTENT", content), **data)


def get_json(url, settings):
    response = requests.get(url, params=settings, timeout=10)
    response.raise_for_status()
    return response.json()


def get_weather(city):
    found = get_json("https://geocoding-api.open-meteo.com/v1/search",
                     {"name": city, "count": 1})
    if not found.get("results"):
        return None, None
    place = found["results"][0]
    weather = get_json("https://api.open-meteo.com/v1/forecast", {
        "latitude": place["latitude"],
        "longitude": place["longitude"],
        "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,apparent_temperature",
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max",
        "timezone": "auto"
    })
    return place, weather


def weather_page(content):
    city = request.args.get("city", "").strip()
    if not city:
        return page('<h2>Please search a city on the <a href="/">Home</a> page.</h2>')
    try:
        place, weather = get_weather(city)
    except requests.RequestException:
        return page("<h2>Could not get data. Please try again.</h2>")
    if place is None:
        return page('<h2>City not found. <a href="/">Try again</a></h2>')

    daily = weather["daily"]
    names = [datetime.strptime(d, "%Y-%m-%d").strftime("%a %d %b") for d in daily["time"]]
    days = list(zip(names, daily["temperature_2m_max"], daily["temperature_2m_min"],
                    daily["precipitation_probability_max"]))
    return page(content, place=place, current=weather["current"], days=days)


@app.before_request
def check_login():
    if request.endpoint != "login" and not session.get("logged_in"):
        return redirect("/login")


@app.route("/login", methods=["GET", "POST"])
def login():
    error = ""
    if request.method == "POST":
        if (request.form["username"] == USERNAME and
                check_password_hash(PASSWORD_HASH, request.form["password"])):
            session["logged_in"] = True
            return redirect("/")
        error = "Wrong username or password."
    return page("""
        <h1>🔐 Login</h1>
        <form method="post">
          <p><input name="username" placeholder="Username" required></p>
          <p><input name="password" type="password" placeholder="Password" required></p>
          <button>Login</button>
          <p>{{ error }}</p>
        </form>
    """, error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


@app.route("/")
def home():
    return page("""
        <h1>⛅ Weather Website</h1>
        <p>Search any city to see its weather.</p>
        <form action="/current">
          <input name="city" placeholder="Enter city name" value="{{ city }}" required>
          <button>Search</button>
        </form>
    """)


@app.route("/current")
def current():
    return weather_page("""
        <h2>📍 {{ place.name }}, {{ place.country }}</h2>
        <div class="temp">{{ current.temperature_2m }}°C</div>
        <p>Feels like: {{ current.apparent_temperature }}°C</p>
        <p>💧 Humidity: {{ current.relative_humidity_2m }}%</p>
        <p>💨 Wind: {{ current.wind_speed_10m }} km/h</p>
    """)


@app.route("/forecast")
def forecast():
    return weather_page("""
        <h2>📅 7-Day Forecast: {{ place.name }}</h2>
        <div class="cards">
          {% for name, high, low, rain in days %}
            <div class="card">
              <b>{{ name }}</b><br>{{ high }}°<br><small>{{ low }}°</small><br>☔ {{ rain }}%
            </div>
          {% endfor %}
        </div>
    """)


@app.route("/about")
def about():
    return page("""
        <h1>About</h1>
        <p>This website is made using Python, Flask and the Open-Meteo API.</p>
    """)


if __name__ == "__main__":
    app.run()