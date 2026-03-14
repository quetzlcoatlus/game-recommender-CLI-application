from flask import Flask, request, jsonify
from dotenv import load_dotenv
import requests
import os

app = Flask(__name__)
load_dotenv()

USER_PREFERENCES_URL = os.getenv("USER_PREFERENCES_URL", 'http://localhost:7003')
GAME_CATALOG_URL = os.getenv("GAME_CATALOG_URL", 'http://localhost:7004')
PORT = int(os.getenv("PORT", 7005))

DEBUG_MODE = os.getenv("DEBUG_MODE") == "True"

@app.route("/")
def home():
    return "Welcome to the Game Recommender Microservice!"

@app.route("/get_recommendations", methods=["POST"])
def get_recommendations():
    """
    Receive a user ID:
     - Retrieve the user preferences from the User Preferences microservice
     - Retrieve the game catalog from the Game Catalog microservice
     - Use a recommendation algorithm to generate game recommendations based on the user preferences and game catalog
     - Return the game recommendations to the user
    """
    user_id = request.get_json().get("user_id")

    # check user id part of response
    if not user_id:
        return jsonify({"error": "couldn't get user_id in request body"}, 400)
    
    # send user ID in request to User Preferences microservice
    preferences_response = requests.post(
        USER_PREFERENCES_URL + '/get_preferences', 
        json={'user_id': user_id}
    )

    # check preferences response
    if not preferences_response.ok:
        return jsonify({"error": "failed to retrieve user preferences"}), 500
    
    user_preferences = preferences_response.json().get("preferences")

    # check format of user_preferences
    print(user_preferences)

    # send request to Game Catalog microservice to get game list
    catalog_response = requests.post(
        GAME_CATALOG_URL + '/match_preferences',
        json={user_preferences}
    )

    if not catalog_response.ok:
        return jsonify({"error": "failed to retrieve games from catalog"}), 500
    
    list_of_games = catalog_response.json().get("games")
    pruned_list_of_games = select_top_n_games_from_list(list_of_games, 10)

    # placeholder for recommendation logic
    return jsonify({"recommendations": [pruned_list_of_games]})

def select_top_n_games_from_list(list_of_games: list, n: int) -> list:
    # Selects top n games from list of tuples (game, n) based on their ranking
    sorted_by_preference_match = sorted(list_of_games, key=lambda x: x[1])

    result_list = []
    for i in range(n):
        result_list.append(sorted_by_preference_match[i])
    return result_list

# Initialize application
if __name__ == "__main__":
    app.run(port=PORT, debug=DEBUG_MODE)