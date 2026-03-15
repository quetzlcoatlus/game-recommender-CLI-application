"""
Classes are screens which are popped and pushed off the view stack
"""

from dataclasses import dataclass
from datetime import datetime
from time import sleep
import requests

from textual.app import App, ComposeResult
from textual.widgets import Header, Input, RichLog
from textual.screen import Screen
from textual.reactive import reactive

from dotenv import load_dotenv
import os

load_dotenv()
import preference_options

HOST = os.getenv("HOST", "http://localhost")

AUTH0_PORT = os.getenv("AUTH0_PORT", 7001)
REDIS_PORT = os.getenv("REDIS_PORT", 7002)
AUTH0_DOMAIN = f"{HOST}:{AUTH0_PORT}"
REDIS_DOMAIN = f"{HOST}:{REDIS_PORT}"

PREFERENCES_PORT = os.getenv("PREFERENCES_PORT", 7003)
PREFERENCES_DOMAIN = f"{HOST}:{PREFERENCES_PORT}"

GAME_RECOMMENDER_PORT = os.getenv("GAME_RECOMMENDER_PORT", 7005)
QUOTE_GENERATOR_PORT = os.getenv("QUOTE_GENERATOR_PORT", 7006)
GAME_RECOMMENDER_DOMAIN = f"{HOST}:{GAME_RECOMMENDER_PORT}"
QUOTE_GENERATOR_DOMAIN = f"{HOST}:{QUOTE_GENERATOR_PORT}"

class AuthState:
    """Class to store authentication state of the app, including username and JWT after login"""
    def __init__(self):
        self.username = ""
        self.jwt = ""

class BaseCLIScreen(Screen):
    """
    Base screen which is the parent of every other screen.
    Includes widgets:
      Header, unnamed
      RichLog, "log"
      Input, "cmd"
      
    CLI-style
    """

    def compose(self) -> ComposeResult:
        # Initializes widgets for the basic screen
        yield Header()
        yield RichLog(id="log")
        yield Input(id="cmd")

    def on_mount(self) -> None:
        # Focuses on the input box and makes header invisible when the screen is initialized
        self.query_one("#cmd", Input).focus()
        self.query_one("HeaderIcon").visible = False

    def _log(self, text: str) -> None:
        # Writes a text string to the RichLog widget on the screen
        self.query_one("#log", RichLog).write(text)

    def clear_input(self) -> None:
        # Clears the text in the Input widget
        self.query_one("#cmd", Input).value = ""

    def get_app(self) -> "GameRecommenderApp":
       # Grabs the application so the screen can interface with it
       return self.app # type: ignore[return-value]


class LoginScreen(BaseCLIScreen):
    """Login screen with username and password prompt."""

    # Username step and password step to facilitate collecting each from the user

    def on_mount(self) -> None:
        super().on_mount()
        app = self.get_app()
        self._log(f"Welcome to {app.TITLE}!")
        self._log("Recommends games based on user preferences.\n")
        self._log("Log in with your credentials to begin.")
        self._log("Submit with Enter.\n")
        # printing the url to the log here
        self._log(f"{AUTH0_DOMAIN}/login?app-type=CLI")

    # Called when user presses enter with textbox highlighted
    def on_input_submitted(self, event: Input.Submitted) -> None:
        app = self.get_app()
        inp = event.input # What the user inputted
        raw = inp.value.strip()

        # If input is a valid token, proceed and save user info
        headers = {"Authorization": raw}
        resp = requests.get(f"{REDIS_DOMAIN}/update_session", headers=headers)
        if not resp.json().get("success"):
            self._log("User verification failed. Login with link again.")
            self.clear_input()
            return
        
        app.auth.jwt = raw
        response_body = resp.json()
        app.auth.username = response_body.get("username")

        # Initialize user if they're new
        user_id = response_body.get("user_id")
        preferences_response = requests.post(
            PREFERENCES_DOMAIN + '/initialize_user', 
            json={'user_id': user_id}
        )
        if not preferences_response.ok:
            print("preferences failed to initialize")

        app.pop_screen()
        app.push_screen(HomeScreen())
        return
            

class HomeScreen(BaseCLIScreen):
    """Home screen with command implementation, traverse to different views"""
    def on_mount(self) -> None:
        super().on_mount()
        app = self.get_app()
        if not verify_user(app.auth.jwt):
            app.pop_screen()
            return
        self._log(f"{app.auth.username} welcome to Game Recommender!")
        self._log("Here you can generate your recommendations or view/edit preferences.")
        self._log("Type 'help' to see commands.\n")
        self._log("Your changes are associated with your user if you quit the app.\n")
        self._log("If you're a new user, type the 'quick start' command to have\ninstructions you can follow for preference setup and a generation\nprinted on the screen!")
        self._log(f"\n{get_random_quote_string()}")

    async def on_input_submitted(self, event: Input.Submitted) -> None:
        raw = event.value.strip()
        self.clear_input()
        if not raw:
            return
        
        cmd, *args = raw.split()
        await self._handle_commands(cmd, args)
        
    async def _handle_commands(self, cmd: str, args: list[str]) -> None:
        """Handles commands associated with the screen"""
        app = self.get_app()

        match cmd.lower():
            case "help":
                self.print_help_message()
            case "logout":
                headers = {"Authorization": app.auth.jwt}
                resp = requests.get(f"{REDIS_DOMAIN}/delete_session", headers=headers)
                if not resp.ok:
                    self._log("Session deletion failed.")
                    self.clear_input()

                app.auth = AuthState()
                app.pop_screen()
                app.push_screen(LoginScreen())
            case "exit":
                await app.action_quit()
            case "view":
                if args[0] == "preferences":
                    app.pop_screen()
                    app.push_screen(ViewPreferences())
                else:
                    self._log("Second word in input is invalid.")
            case "edit":
                if args[0] == "preferences":
                    app.pop_screen()
                    app.push_screen(EditPreferences())
                else:
                    self._log("Second word in input is invalid.")
            case "quick":
                if len(args) != 1:
                    self._log("Too many arguments.")
                elif args[0] == "start":
                    self.print_quick_start_message()
                else:
                    self._log("Second word in input is invalid.")
            case "generate":
                if len(args) != 1 or args[0] != "recommendations":
                    self._log("Needs to be followed with 'recommendations' exactly.")
                else:
                    user_id = verify_user(app.auth.jwt)
                    recommendations = generate_recommendations(user_id)
                    self._log("\nRecommendations:")
                    for recommendation in recommendations:
                        self._log(recommendation)
            case _:
                self._log("Unrecognized input.")

    def print_help_message(self) -> None:
        # Print help message associated with each command associated with screen
        self._log("\nhelp - Shows a list of commands with usage information")
        self._log("logout - Log out of current user (returns to login screen)")
        self._log("exit - Quits the application")
        self._log("view preferences - Shows a screen with a list of current user's preferences")
        self._log("edit preferences - Shows a screen with a list of current user's preferences and shows how to edit them")
        self._log("generate recommendations - Prints to the screen with a list of recommendations that match user preferences")
        self._log("quick start - Shows a basic guide for how to use this application")

    def print_quick_start_message(self) -> None:
        self._log("\nSince you're logged in, head to edit preferences!")
        self._log("From there, edit whichever preference you want the recommender to consider.")
        self._log("Once the preferences are to your liking, return home and run 'recommend games'\nto receive your recommendations!")


class ViewPreferences(BaseCLIScreen):
    """Screen where user views the preferences associated with their account"""
    def on_mount(self) -> None:
        app = self.get_app()
        if not verify_user(app.auth.jwt):
            app.pop_screen()
            return
        self._log(f"Viewing preferences of {app.auth.username}")
        self._log(f"Preferences determine how the recommender decides what to recommend.")
        self._log("Type 'exit' to return to the home screen or 'edit preferences'\nto jump to that screen immediately.\n")
        
        self.print_user_preferences()
    
    def on_input_submitted(self, event: Input.Submitted) -> None:
        raw = event.value.strip()
        self.clear_input()
        if not raw:
            return
        
        cmd, *args = raw.split()
        self._handle_commands(cmd, args)
    
    def _handle_commands(self, cmd: str, args: list[str]) -> None:
        # return await super()._handle_commands(cmd, args)
        app = self.get_app()

        match cmd.lower():
            case "exit":
                app.pop_screen()
                app.push_screen(HomeScreen())
            case "edit":
                if len(args) != 1:
                    self._log("Too many arguments.")
                elif args[0] == "preferences":
                    app.pop_screen()
                    app.push_screen(EditPreferences())
                else:
                    self._log("Second word in input is invalid.")
            case _:
                self._log("Unrecognized input.")

    def print_user_preferences(self) -> None:
        """Prints preference dictionary associated with user"""
        # Send request to preferences database
        app = self.get_app()
        user_id = verify_user(app.auth.jwt)

        preferences_response = requests.post(
            PREFERENCES_DOMAIN + '/get_preferences', 
            json={'user_id': user_id}
        )

        preferences = preferences_response.json().get("preferences")
        for preference in preferences.items():
            self._log(preference[0] + ": " + str(preference[1]))


class EditPreferences(BaseCLIScreen):
    """Screen where user edits the preferences associated with their account"""
    def on_mount(self) -> None:
        app = self.get_app()
        if not verify_user(app.auth.jwt):
            app.pop_screen()
            return
        self._log(f"Editing preferences of {app.auth.username}")
        self._log("Preferences determine how the recommender decides what to recommend.\n")
        self._log("Type 'edit <preference>' or (e <preference>) followed by the name of the\npreference (e.g. genre) to go to a screen with\noptions to add or remove preferences.")
        self._log("Type 'exit' to return to the home screen.\n")

        self.print_user_preferences()
    
    def on_input_submitted(self, event: Input.Submitted) -> None:
        raw = event.value.strip()
        self.clear_input()
        if not raw:
            return
        
        cmd, *args = raw.split()
        self._handle_commands(cmd, args)
    
    def _handle_commands(self, cmd: str, args: list[str]) -> None:
        # return await super()._handle_commands(cmd, args)
        app = self.get_app()

        match cmd.lower():
            case "exit":
                app.pop_screen()
                app.push_screen(HomeScreen())
            case "edit" | "e":
                if len(args) != 1:
                    self._log("Too many arguments.")
                elif args[0] in ("genre", "genres"):
                    app.pop_screen()
                    app.push_screen(EditGenrePreference())
                elif args[0] in ("date", "dates"):
                    app.pop_screen()
                    app.push_screen(EditDatePreference())
                else:
                    self._log("Second word in input is invalid.")
            case _:
                self._log("Unrecognized input.")

    def print_user_preferences(self) -> None:
        """prints preference dictionary associated with user"""
        # Send request to preferences database
        app = self.get_app()
        user_id = verify_user(app.auth.jwt)

        preferences_response = requests.post(
            PREFERENCES_DOMAIN + '/get_preferences', 
            json={'user_id': user_id}
        )

        preferences = preferences_response.json().get("preferences")
        for preference in preferences.items():
            self._log(preference[0] + ": " + str(preference[1]))


class EditGenrePreference(BaseCLIScreen):
    """Screen where user edits the genres associated with their account"""
    def __init__(self):
        super().__init__()
        self.preference = "genre"
        self.valid_options = preference_options.get_options(self.preference)

    def on_mount(self) -> None:
        app = self.get_app()
        if not verify_user(app.auth.jwt):
            app.pop_screen()
            return
        self._log(f"Editing {self.preference} of {app.auth.username}")
        self._log("Type 'exit' to return to the edit screen or\nadd/delete (a/d) followed by the name of the genre\nto add or remove a particular genre from your preferences.\n")
        self._log("Preferences determine how the recommender\ndecides what to recommend.\n")
        self._log(f"{self.preference.capitalize()} Options: \n")
        self.print_preference_options(self.preference)
        self._log("")
        self.print_user_preference(self.preference)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        raw = event.value.strip()
        self.clear_input()
        if not raw:
            return
        
        cmd, *args = raw.split()
        self._handle_commands(cmd, args)
    
    def _handle_commands(self, cmd: str, args: list[str]) -> None:
        # return await super()._handle_commands(cmd, args)
        app = self.get_app()

        match cmd.lower():
            case "exit":
                app.pop_screen()
                app.push_screen(EditPreferences())
            case "add" | "a":
                if len(args) != 1:
                    self._log("Too many arguments.")
                elif args[0] in self.valid_options:
                    user_id = verify_user(app.auth.jwt)
                    add_genre_preference(user_id, args[0])
                    self.print_user_preference(self.preference)
                else:
                    self._log("Invalid genre option.")
            case "delete" | "d":
                if len(args) != 1:
                    self._log("Too many arguments.")
                elif args[0] in self.valid_options:
                    user_id = verify_user(app.auth.jwt)
                    delete_genre_preference(user_id, args[0])
                    self.print_user_preference(self.preference)
                else:
                    self._log("Invalid genre option.")
            case _:
                self._log("Unrecognized input.")

    def print_preference_options(self, preference: str):
        # Logs all unique options the preference can be assigned
        for option in preference_options.get_options(preference):
            self._log(option)

    def print_user_preference(self, preference: str):
        """prints preference dictionary associated with user"""
        # Send request to preferences database
        app = self.get_app()
        user_id = verify_user(app.auth.jwt)

        preferences_response = requests.post(
            PREFERENCES_DOMAIN + '/get_preferences', 
            json={
                'user_id': user_id,
                'preference': preference
                }
        )

        preferences = preferences_response.json().get("preferences")
        for preference in preferences.items():
            self._log(preference[0] + ": " + str(preference[1]))

class EditDatePreference(BaseCLIScreen):
    """Screen where user edits the genres associated with their account"""
    def __init__(self):
        super().__init__()
        self.preference = "date"

    def on_mount(self) -> None:
        app = self.get_app()
        if not verify_user(app.auth.jwt):
            app.pop_screen()
            return
        self._log(f"Editing {self.preference} of {app.auth.username}")
        self._log("Type 'exit' to return to the edit screen or\ pdate (u) followed by and start_date and end_date in format 'YYYY-MM-DD' \nto update startdate or enddate in your preferences.")
        self._log("startdate must be before enddate (they can be the same).")
        self._log("Examples")
        self._log("u 2006-01-01 2016-01-01")
        self._log("u none 2016-01-01")
        self._log("u None none")

        self._log("Preferences determine how the recommender\ndecides what to recommend.\n")
        self._log(f"{self.preference.capitalize()} Options: \n")
        self.print_preference_options(self.preference)
        self._log("")
        self.print_user_preference(self.preference)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        raw = event.value.strip()
        self.clear_input()
        if not raw:
            return
        
        cmd, *args = raw.split()
        self._handle_commands(cmd, args)
    
    def _handle_commands(self, cmd: str, args: list[str]) -> None:
        # return await super()._handle_commands(cmd, args)
        app = self.get_app()

        match cmd.lower():
            case "exit":
                app.pop_screen()
                app.push_screen(EditPreferences())
            case "update" | "u":
                if len(args) != 2:
                    self._log("Needs exactly 2 arguments for command.")
                else:
                    try:
                        user_id = verify_user(app.auth.jwt)
                        update_date_preference(user_id, args[0], args[1])
                        self.print_user_preference(self.preference)
                    except ValueError:
                        self._log("Invalid date format in second argument.")
            case _:
                self._log("Unrecognized input.")

    def print_preference_options(self, preference: str):
        # Logs all unique options the preference can be assigned
        for option in preference_options.get_options(preference):
            self._log(option)

    def print_user_preference(self, preference: str):
        """prints preference dictionary associated with user"""
        # Send request to preferences database
        app = self.get_app()
        user_id = verify_user(app.auth.jwt)

        preferences_response = requests.post(
            PREFERENCES_DOMAIN + '/get_preferences', 
            json={
                'user_id': user_id,
                'preference': preference
                }
        )

        preferences = preferences_response.json().get("preferences")
        for preference in preferences.items():
            self._log(preference[0] + ": " + str(preference[1]))


class GameRecommenderApp(App):
    """Textual app which recommends games and interfaces with microservices"""

    ENABLE_COMMAND_PALETTE = False
    TITLE = "Game Recommender"
    SUB_TITLE = "Get recommendations for games based on your preferences!"

    def __init__(self):
        super().__init__() # Initializes the app
        self.auth = AuthState() # Sets the base authentication state for the app, changes after user login

    def on_mount(self) -> None:
        """Runs when the app is started."""
        self.push_screen(LoginScreen())

def verify_user(jwt: str) -> str:
    """Returns user id or empty string if user session is inactive"""
    headers = {"Authorization": jwt}
    resp = requests.get(f"{REDIS_DOMAIN}/update_session", headers=headers)
    return resp.json().get("user_id")

def add_genre_preference(user_id: str, genre: str):
    # Send request to preferences database
    return requests.post(
        PREFERENCES_DOMAIN + '/add_preference', 
        json={
            'user_id': user_id,
            'preference': "genre",
            'preference_values': [genre]
            }
    )

def update_date_preference(user_id: str, start_date: str, end_date: str):
    # Send request to preferences database
    if start_date in ("None", "none"):
        start_date = None
    if end_date in ("None", "none"):
        end_date = None

    return requests.post(
        PREFERENCES_DOMAIN + '/update_preference', 
        json={
            'user_id': user_id,
            'preference': "date",
            'preference_values': [start_date, end_date]
            }
    )

def delete_genre_preference(user_id: str, genre: str):
    # Send request to preferences database
    return requests.post(
        PREFERENCES_DOMAIN + '/delete_preference', 
        json={
            'user_id': user_id,
            'preference': "genre",
            'preference_values': [genre]
            }
    )

def generate_recommendations(user_id: str) -> list:
    recommender_response = requests.post(
        GAME_RECOMMENDER_DOMAIN + '/get_recommendations', 
        json={
            'user_id': user_id,
            }
    )
    recommendations = recommender_response.json().get("recommendations")
    return recommendations


def get_random_quote_string():
    quote_response = requests.post(
        QUOTE_GENERATOR_DOMAIN + '/quote', 
        json={
            'category': 'video_game',
            }
    )
    if not quote_response.ok:
        return quote_response.json().get("error")
    
    return f"{quote_response.json().get("quote")} -{quote_response.json().get("source")}"

if __name__ == "__main__":
    GameRecommenderApp().run()