import requests


def get_place(city):
    url = "https://geocoding-api.open-meteo.com/v1/search"
    response = requests.get(url, params={"name": city, "count": 1}, timeout=10)
    response.raise_for_status()
    results = response.json().get("results")
    if results:
        return results[0]
    return None


def get_weather(place):
    url = "https://api.open-meteo.com/v1/forecast"
    settings = {
        "latitude": place["latitude"],
        "longitude": place["longitude"],
        "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,apparent_temperature"
    }
    response = requests.get(url, params=settings, timeout=10)
    response.raise_for_status()
    return response.json()["current"]


while True:
    city = input("\nEnter city name (or 'exit'): ").strip()
    if city.lower() == "exit":
        break
    if not city:
        continue

    try:
        place = get_place(city)
        if place is None:
            print("City not found.")
            continue
        current = get_weather(place)
    except requests.RequestException:
        print("Could not get data. Check your internet and try again.")
        continue

    print(f"\n--- {place['name']}, {place.get('country', '')} ---")
    print("Temperature:", current["temperature_2m"], "°C")
    print("Feels like:", current["apparent_temperature"], "°C")
    print("Humidity:", current["relative_humidity_2m"], "%")
    print("Wind speed:", current["wind_speed_10m"], "km/h")