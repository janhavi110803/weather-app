import tkinter as tk
from datetime import datetime
import requests

BG = "#0f172a"
CARD = "#1e293b"
WHITE = "#f8fafc"
GREY = "#94a3b8"
BLUE = "#38bdf8"


def get_json(url, settings):
    response = requests.get(url, params=settings, timeout=10)
    response.raise_for_status()
    return response.json()


def make_label(parent, text="", size=11, color=WHITE, bg=BG, bold=False):
    font = ("Segoe UI", size, "bold" if bold else "normal")
    return tk.Label(parent, text=text, font=font, fg=color, bg=bg)


def clear(message=""):
    city_label.config(text=message)
    temp_label.config(text="")
    info_label.config(text="")
    for box in forecast_frame.winfo_children():
        box.destroy()


def show_weather(event=None):
    city = city_entry.get().strip()
    if not city:
        clear("Please enter a city name.")
        return
    try:
        data = get_json("https://geocoding-api.open-meteo.com/v1/search",
                        {"name": city, "count": 1})
        if not data.get("results"):
            clear("City not found.")
            return
        place = data["results"][0]
        weather = get_json("https://api.open-meteo.com/v1/forecast", {
            "latitude": place["latitude"],
            "longitude": place["longitude"],
            "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,apparent_temperature",
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max",
            "timezone": "auto"
        })
    except requests.RequestException:
        clear("Could not get data. Please try again.")
        return

    clear(f"📍 {place['name']}, {place.get('country', '')}")
    current = weather["current"]
    temp_label.config(text=f"{current['temperature_2m']}°C")
    info_label.config(text=(
        f"Feels like {current['apparent_temperature']}°C    "
        f"💧 {current['relative_humidity_2m']}%    "
        f"💨 {current['wind_speed_10m']} km/h"
    ))

    daily = weather["daily"]
    for i, day in enumerate(daily["time"]):
        card = tk.Frame(forecast_frame, bg=CARD, padx=10, pady=10)
        card.grid(row=0, column=i, padx=4)
        name = datetime.strptime(day, "%Y-%m-%d").strftime("%a")
        rain = daily["precipitation_probability_max"][i]
        make_label(card, name, 11, GREY, CARD, True).pack()
        make_label(card, f"{daily['temperature_2m_max'][i]}°", 14, WHITE, CARD, True).pack()
        make_label(card, f"{daily['temperature_2m_min'][i]}°", 10, GREY, CARD).pack()
        make_label(card, f"☔ {rain}%", 10, BLUE, CARD).pack()


window = tk.Tk()
window.title("Weather App")
window.geometry("680x480")
window.configure(bg=BG)

make_label(window, "⛅ Weather App", 22, bold=True).pack(pady=15)

search = tk.Frame(window, bg=BG)
search.pack()
city_entry = tk.Entry(search, font=("Segoe UI", 14), width=22, relief="flat")
city_entry.pack(side="left", ipady=5)
city_entry.bind("<Return>", show_weather)
city_entry.focus()
tk.Button(search, text="Search", font=("Segoe UI", 11, "bold"), bg=BLUE, fg=BG,
          relief="flat", padx=15, command=show_weather).pack(side="left", padx=8)

city_label = make_label(window, "Enter a city to see the weather", 14, GREY)
city_label.pack(pady=(20, 0))
temp_label = make_label(window, size=48, bold=True)
temp_label.pack()
info_label = make_label(window, size=11, color=GREY)
info_label.pack()

forecast_frame = tk.Frame(window, bg=BG)
forecast_frame.pack(pady=20)

window.mainloop()