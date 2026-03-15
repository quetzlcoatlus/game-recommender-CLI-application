from flask import Flask, request, jsonify
from dotenv import load_dotenv

import os
import pandas as pd

app = Flask(__name__)
load_dotenv()

PORT = int(os.getenv("PORT", 7005))
DEBUG_MODE = os.getenv("DEBUG_MODE") == "True"
DATASET_PATH = os.getenv("DATASET_PATH")

@app.route("/")
def home():
    return "Welcome to the Game Catalog Microservice!"

@app.route("/match_preferences", methods=["POST"])
def match_preferences():
    """
    Receive a set of user preferences:
     - Retrieve the game catalog from the .csv
     - Use a matching algorithm to find games that match the user preferences
     - Return the matching games to the user with number of matches associated
        - Date within range is one match
        - X genres matching for each game is X matches
    """
    user_preferences = request.get_json().get("preferences")

    # Handle preferences and edge cases
    if err := handle_preferences(user_preferences):
        return err
    
    date_preferences = user_preferences.get("date")
    genre_preferences = user_preferences.get("genre")

    games = pd.read_json(DATASET_PATH)
    games = prepare_games_data(games)
    
    # Grab matches from data frame within start and end date
    # If they match, add as Game object in matching_games
    if date_preferences:
        games = filter_games_by_date_range(date_preferences, games)
        
    matching_games = []
    if genre_preferences:
        populate_matching_games_based_on_genre_preferences(genre_preferences, games, matching_games)

    game_matches = {}
    for game in matching_games:
        # Add each to dictionary
        game_matches[game[0]] = game[1]

    return jsonify(game_matches), 200
    
def handle_preferences(user_preferences):
    if not user_preferences:
        return jsonify({"error": "no preferences in request"}), 400
    
def prepare_games_data(games):
    games = games[["name", "published_store", "genres"]]
    games["published_store"] = pd.to_datetime(games["published_store"])
    games["name"] = games["name"].astype(str)
    games["genres"] = games["genres"].astype(str)
    return games

def filter_games_by_date_range(date_preferences, games):
    start_date = pd.to_datetime(date_preferences[0])
    end_date = pd.to_datetime(date_preferences[1])

    if pd.isna(start_date) and pd.isna(end_date):
        return games
    elif pd.isna(start_date):
        mask = games["published_store"].le(end_date)
    elif pd.isna(end_date):
        mask = games["published_store"].ge(start_date)
    else:
        mask = games["published_store"].between(start_date, end_date, inclusive="both")

    # Prune games by date range
    return games[mask]

def populate_matching_games_based_on_genre_preferences(genre_preferences, games, matching_games):
    # Check if genre_preferences matches any values in genres for each game
    for row in games.itertuples():
        genre_matches = 0

        for genre in row.genres.split(','):
            # Count how many genres are in genres
            if genre in genre_preferences:
                genre_matches += 1
            
        if genre_matches != 0:
            if row.name not in (name for name, _ in matching_games):
                matching_games.append([row.name, genre_matches])
            else:
                # Find the row with the name and iterate by 1
                for game in matching_games:
                    if row.name == game[0]:
                        game[1] = game[1] + genre_matches

# Initialize application
if __name__ == "__main__":
    app.run(port=PORT, debug=DEBUG_MODE)