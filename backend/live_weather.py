"""
Live weather conditions service using Open-Meteo API.
"""
from __future__ import annotations

import urllib.request
import urllib.parse
import json
from datetime import datetime
from typing import Any, Dict


# Geocoding API (Open-Meteo)
GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"


def geocode_place(place: str) -> Dict[str, float]:
    """
    Get latitude and longitude for a place name.
    """
    params = urllib.parse.urlencode({"name": place, "count": 1, "format": "json"})
    url = f"{GEOCODE_URL}?{params}"
    
    try:
        with urllib.request.urlopen(url, timeout=10) as response:
            data = json.loads(response.read().decode())
            if not data.get("results"):
                raise ValueError(f"Place '{place}' not found")
            result = data["results"][0]
            return {
                "latitude": result["latitude"],
                "longitude": result["longitude"],
                "name": result.get("name", place),
                "country": result.get("country", ""),
            }
    except urllib.error.URLError as e:
        raise ValueError(f"Failed to geocode place: {e}")


def get_weather(lat: float, lon: float) -> Dict[str, Any]:
    """
    Get current weather conditions.
    """
    params = urllib.parse.urlencode({
        "latitude": lat,
        "longitude": lon,
        "current_weather": "true",
        "hourly": "temperature_2m,relativehumidity_2m,precipitation",
        "forecast_days": 1,
    })
    url = f"{WEATHER_URL}?{params}"
    
    try:
        with urllib.request.urlopen(url, timeout=10) as response:
            data = json.loads(response.read().decode())
            current = data.get("current_weather", {})
            hourly = data.get("hourly", {})
            
            # Get current hour data
            temp = current.get("temperature", 25)
            
            # Average humidity and precipitation from hourly data
            humidity_values = hourly.get("relativehumidity_2m", [60])
            precip_values = hourly.get("precipitation", [0])
            
            humidity = sum(humidity_values[:24]) / max(1, len(humidity_values[:24]))
            rainfall = sum(precip_values[:24])  # Total for the day
            
            return {
                "temperature_c": temp,
                "humidity_pct": humidity,
                "rainfall_mm": rainfall,
            }
    except urllib.error.URLError as e:
        raise ValueError(f"Failed to fetch weather: {e}")


def suggest_region(lat: float, humidity: float, temp: float) -> str:
    """
    Suggest region classification based on location and weather.
    """
    # Simplified region suggestion based on conditions
    if humidity > 75:
        return "coastal"
    elif humidity < 40:
        return "arid"
    elif temp < 15:
        return "cold"
    else:
        return "composite"


def fetch_live_conditions(place: str) -> Dict[str, Any]:
    """
    Fetch live weather conditions for a place.
    Returns temperature, humidity, rainfall, and suggested region.
    """
    geo = geocode_place(place)
    weather = get_weather(geo["latitude"], geo["longitude"])
    
    region = suggest_region(
        geo["latitude"],
        weather["humidity_pct"],
        weather["temperature_c"],
    )
    
    return {
        "place": geo["name"],
        "country": geo["country"],
        "latitude": geo["latitude"],
        "longitude": geo["longitude"],
        "ambient_temp_c": round(weather["temperature_c"], 1),
        "relative_humidity_pct": round(weather["humidity_pct"], 1),
        "rainfall_mm_day": round(weather["rainfall_mm"], 1),
        "region_suggested": region,
        "timestamp": datetime.utcnow().isoformat(),
    }
