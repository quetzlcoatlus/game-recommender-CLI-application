from flask import Flask, request, jsonify
from dotenv import load_dotenv

import os
import pandas as pd

app = Flask(__name__)
load_dotenv()

PORT = int(os.getenv("PORT", 7005))
DEBUG_MODE = os.getenv("DEBUG_MODE") == "True"



@app.route("/")
def home():
    return "Welcome to the Game Catalog Microservice!"

@app.route("/match_preferences", methods=["POST"])
def match_preferences():
    """
    Receive a set of user preferences:
     - Retrieve the game catalog from the .csv
     - Use a matching algorithm to find games that match the user preferences
     - Return the matching games to the user
    """
    user_preferences = request.get_json().get("preferences")

    # Handle preferences and edge cases
    if err := handle_preferences(user_preferences):
        return err
    
    date_preferences = user_preferences.get("date")
    genre_preferences = user_preferences.get("genre")

    games = pd.read_json("steamdb.json")
    matching_games = []

    if date_preferences:
        start_date = pd.to_datetime(date_preferences[0])
        end_date = pd.to_datetime(date_preferences[1])
        matched = games[games["published_store"].between(start_date, end_date)]

    # Grab matches from data frame within start and end date
    # If they match, add as Game object in matching_games


    if genre_preferences:
        genre_list = [g.strip().lower() for g in genre_preferences]
        matched = matched[
            matched["genres"].apply(
                lambda g: any(pref in g.lower() for pref in genre_list) if isinstance(g, str) else False
            )
        ]

    return jsonify({"matching_games": matching_games})

class Game:
    """Used to keep track of matches and names for each game"""
    def __init__(self, name: str):
        self.name = name
        self.match_count = 0

    def game_to_dict(self):
        return {
            'name': self.name,
            'match_count': self.match_count
        }
    
def handle_preferences(user_preferences):
    if not user_preferences:
        return jsonify({"error": "no preferences in request"}), 400


# Initialize application
if __name__ == "__main__":
    app.run(port=PORT, debug=DEBUG_MODE)