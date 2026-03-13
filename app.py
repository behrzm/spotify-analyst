from dotenv import load_dotenv
load_dotenv()

import os
import requests
from flask import Flask, redirect, request, session, render_template, url_for
from urllib.parse import urlencode
import secrets
from collections import Counter
from datetime import datetime

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET", "fallback-secret")

# ── Spotify credentials — вставь свои значения ─────────────────────────
CLIENT_ID     = os.environ.get("SPOTIFY_CLIENT_ID", "")
CLIENT_SECRET = os.environ.get("SPOTIFY_CLIENT_SECRET", "")
REDIRECT_URI  = os.environ.get("SPOTIFY_REDIRECT_URI", "http://127.0.0.1:5000/callback")

SCOPE = (
    "user-top-read "
    "user-read-recently-played "
    "user-read-private "
    "user-read-email"
)

AUTH_URL  = "https://accounts.spotify.com/authorize"
TOKEN_URL = "https://accounts.spotify.com/api/token"
API_BASE  = "https://api.spotify.com/v1"

def spotify_get(endpoint, token, params=None):
    r = requests.get(
        f"{API_BASE}{endpoint}",
        headers={"Authorization": f"Bearer {token}"},
        params=params or {},
        timeout=10,
    )
    r.raise_for_status()
    return r.json()

def vibe_label(energy_score, valence_score):
    if valence_score > 0.5 and energy_score > 0.5:
        return "Euphoric Party Animal 🎉"
    if valence_score > 0.5 and energy_score <= 0.5:
        return "Cozy Sunshine Dreamer ☀️"
    if valence_score <= 0.3 and energy_score > 0.5:
        return "Intense Rebel 🔥"
    if valence_score <= 0.3 and energy_score <= 0.3:
        return "Melancholic Poet 🌙"
    return "Balanced Explorer 🎵"

def energy_label(e):
    if e > 0.6: return "Высокая"
    if e > 0.3: return "Средняя"
    return "Низкая"

def danceability_label(d):
    if d > 0.6: return "Огонь 🕺"
    if d > 0.35: return "Можно двигаться"
    return "Скорее нет"

def genre_score(genre_str, keywords):
    hits = sum(1 for k in keywords if k in genre_str)
    return min(round(hits / max(len(keywords), 1), 2), 1.0)

def compute_analytics(token, time_range="medium_term"):
    top_tracks  = spotify_get("/me/top/tracks",  token, {"limit": 50, "time_range": time_range})["items"]
    top_artists = spotify_get("/me/top/artists", token, {"limit": 50, "time_range": time_range})["items"]
    recent      = spotify_get("/me/player/recently-played", token, {"limit": 50})["items"]

    all_genres = []
    for a in top_artists:
        all_genres.extend(a.get("genres", []))
    genre_counts = Counter(all_genres).most_common(10)
    genre_str    = " ".join(all_genres).lower()

    avgs = {
        "energy":           genre_score(genre_str, ["metal","rock","punk","edm","electronic","dance","trap","drill","hardstyle","rave","dubstep"]),
        "valence":          genre_score(genre_str, ["pop","dance","happy","tropical","funk","disco","reggae","latin","soul","kpop"]),
        "danceability":     genre_score(genre_str, ["dance","pop","hip hop","r&b","reggaeton","afrobeats","funk","edm","club","house"]),
        "acousticness":     genre_score(genre_str, ["acoustic","folk","singer-songwriter","classical","country","indie folk","ambient","neo-soul"]),
        "instrumentalness": genre_score(genre_str, ["classical","jazz","ambient","instrumental","post-rock","progressive","soundtrack","new age"]),
        "speechiness":      genre_score(genre_str, ["rap","hip hop","spoken word","comedy","trap","drill","grime","conscious hip hop"]),
        "loudness": 0.5,
        "tempo":    0.5,
    }

    weekday_counts = Counter()
    hour_counts    = Counter()
    for item in recent:
        played_at = item.get("played_at", "")
        if played_at:
            dt = datetime.strptime(played_at[:19], "%Y-%m-%dT%H:%M:%S")
            weekday_counts[dt.strftime("%a")] += 1
            hour_counts[dt.hour] += 1

    days_order   = ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"]
    weekday_data = {d: weekday_counts.get(d, 0) for d in days_order}

    top5_artists = [
        {"name": a["name"], "popularity": a.get("popularity", 0),
         "image": a["images"][0]["url"] if a.get("images") else "",
         "genres": a.get("genres", [])[:2]}
        for a in top_artists[:5]
    ]
    top5_tracks = [
        {"name": t["name"], "artist": t["artists"][0]["name"],
         "image": t["album"]["images"][0]["url"] if t["album"].get("images") else "",
         "popularity": t.get("popularity", 0)}
        for t in top_tracks[:5]
    ]

    popularities = [a.get("popularity", 50) for a in top_artists]
    avg_pop   = sum(popularities) / len(popularities) if popularities else 50
    obscurity = round((100 - avg_pop) / 100 * 100, 1)

    return {
        "vibe":               vibe_label(avgs["energy"], avgs["valence"]),
        "avgs":               avgs,
        "genre_counts":       genre_counts,
        "weekday_data":       weekday_data,
        "hour_counts":        dict(hour_counts.most_common(24)),
        "top5_artists":       top5_artists,
        "top5_tracks":        top5_tracks,
        "obscurity":          obscurity,
        "energy_label":       energy_label(avgs["energy"]),
        "danceability_label": danceability_label(avgs["danceability"]),
        "time_range":         time_range,
        "total_artists":      len(top_artists),
        "total_tracks":       len(top_tracks),
    }

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/login")
def login():
    state = secrets.token_hex(16)
    session["oauth_state"] = state
    params = {
        "client_id":     CLIENT_ID,
        "response_type": "code",
        "redirect_uri":  REDIRECT_URI,
        "scope":         SCOPE,
        "state":         state,
        "show_dialog":   "true",
    }
    return redirect(f"{AUTH_URL}?{urlencode(params)}")

@app.route("/callback")
def callback():
    error = request.args.get("error")
    if error:
        return render_template("error.html", message=f"Spotify вернул ошибку: {error}")
    code  = request.args.get("code")
    state = request.args.get("state")
    if state != session.get("oauth_state"):
        return render_template("error.html", message="Неверный state — попробуйте снова.")
    r = requests.post(TOKEN_URL, data={
        "grant_type":    "authorization_code",
        "code":          code,
        "redirect_uri":  REDIRECT_URI,
        "client_id":     CLIENT_ID,
        "client_secret": CLIENT_SECRET,
    }, timeout=10)
    r.raise_for_status()
    token_data = r.json()
    session["access_token"]  = token_data["access_token"]
    session["refresh_token"] = token_data.get("refresh_token")
    return redirect(url_for("dashboard"))

@app.route("/dashboard")
def dashboard():
    token = session.get("access_token")
    if not token:
        return redirect(url_for("index"))
    time_range = request.args.get("range", "medium_term")
    try:
        me   = spotify_get("/me", token)
        data = compute_analytics(token, time_range)
        data["user"] = {
            "name":  me.get("display_name", "Слушатель"),
            "image": me["images"][0]["url"] if me.get("images") else "",
            "email": me.get("email", ""),
        }
        return render_template("dashboard.html", data=data)
    except Exception as e:
        import traceback
        return f"<pre style='color:red;padding:2rem'>{traceback.format_exc()}</pre>"

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))

if __name__ == "__main__":
    app.run(debug=True, port=5000)