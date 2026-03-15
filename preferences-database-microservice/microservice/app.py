from flask import Flask, request, jsonify
from dotenv import load_dotenv
from contextlib import contextmanager
from datetime import datetime
import mysql.connector
import os

load_dotenv()

# Instance variables that control the Flask app and MySQL connection
app = Flask(__name__)
PORT = os.getenv('PORT', 7003)
DEBUG_MODE = os.getenv('DEBUG_MODE') == 'True'

dbconfig = {
    'host':       os.getenv('MYSQL_DATABASE_HOST'),
    'port':       int(os.getenv('MYSQL_DATABASE_PORT')),
    'user':       os.getenv('MYSQL_DATABASE_USER'),
    'password':   os.getenv('MYSQL_DATABASE_PASSWORD'),
    'database':   os.getenv('MYSQL_DATABASE_DB')
}

mysql_pool = mysql.connector.pooling.MySQLConnectionPool(**dbconfig)

# Route Endpoints
# TODO: Add endpoints for CRUD operations on user preferences
@app.route('/')
def home():
    return "User Preferences Microservice Running!"


@app.route('/initialize_user', methods=['POST'])
def initialize_user():
    """
    Use CALL sp_create_user_preferences(user_id) to 
    initialize preferences for a new user.
    Look for user_id in the request body, then call the 
    stored procedure to set up default preferences.

    Assumes user ID has been validated by Redis microservice
    and is being passed from there.
    """
    data = request.get_json()
    if err := validate_request_data(data, ['user_id']):
        return err

    return initialize_user_preferences_in_db(data)


@app.route('/add_preference', methods=['POST'])
def add_preference():
    """
    Look for user_id and preference data:
    - If either doesn't exist, error
    - If both exist, continue

    Look for which preference is being added (genre):
    - If genre, call sp_create_user_genre_preference(user_id, genre)
    - Else, error
    """
    data = request.get_json()
    if err := validate_request_data(data, ['user_id', 'preference', 'preference_values']):
        return err
    
    if err := validate_preference_values_for_add_and_delete_preference(data['preference'], data['preference_values']):
        return err

    return add_genre_preference_to_db(data)


@app.route('/get_preferences', methods=['POST'])
def get_preferences():
    """
    Use CALL sp_user_preferences(user_id) to 
    retrieve preferences for a user.
    Look for user_id in the request body, then call the 
    stored procedure to retrieve.

    Assumes user ID has been validated by Redis microservice
    and is being passed from there.

    If the body has a 'preference' value, only grabs that preference
    """
    data = request.get_json()
    if err := validate_request_data_get_preferences(data):
        return err

    if err := validate_preference_for_get_preferences(data.get('preference')):
        return err

    return get_preferences_from_db(data)


@app.route('/update_preference', methods=['POST'])
def update_preference():
    """
    Look for user_id and preference data:
    - If either doesn't exist, error
    - If both exist, continue

    Look for which preference is being updated (date):
    - If date range, call sp_create_user_date_preference(user_id, start_date, end_date)
    - Else, error
    """
    data = request.get_json()
    if err := validate_request_data(data, ['user_id', 'preference', 'preference_values']):
        return err

    if err := validate_preference_values_for_update_preference(data['preference'], data['preference_values']):
        return err

    return update_date_preference_in_db(data)


@app.route('/delete_preference', methods=['POST'])
def delete_preference():
    """
    Look for user_id and preference data:
    - If either doesn't exist, error
    - If both exist, continue

    Look for which preference is being deleted (genre):
    - If genre, call sp_delete_user_genre_preference(user_id, genre)
    - Else, error
    """
    data = request.get_json()
    if err := validate_request_data(data, ['user_id', 'preference', 'preference_values']):
        return err

    if err := validate_preference_values_for_add_and_delete_preference(data['preference'], data['preference_values']):
        return err

    return delete_genre_preference_from_db(data)
    
# ====================
# Helper Methods
# ====================

def validate_request_data(data, required_keys):
    """
    Helper method to validate that the request body contains the required keys and has the correct number of elements.
    Returns a Flask response with an error message if validation fails, or None if validation succeeds.
    """
    if not data or any(key not in data for key in required_keys):
        return jsonify({
            'success': False,
            'error': f'{", ".join(required_keys)} are required in the request body'
        }), 400
    if len(data) != len(required_keys):
        return jsonify({
            'success': False,
            'error': f'Request body must contain exactly {len(required_keys)} elements: {", ".join(required_keys)}'
        }), 400
    return None


def validate_request_data_get_preferences(data):
    """Helper method to validate the request body for the get_preferences endpoint, which has different requirements than other endpoints."""
    if not data or 'user_id' not in data:
        return jsonify({'success': False, 'error': 'user_id is required in the request body'}), 400
    if len(data) != 1:
        if len(data) != 2 or 'preference' not in data:
            return jsonify({
                'success': False,
                'error': 'Request body must contain exactly 2 elements if requesting a preference: user_id, preference'
            }), 400
    return None


@contextmanager
def get_cursor():
    """Context manager to get a MySQL cursor and ensure proper cleanup"""
    connection = mysql_pool.get_connection()
    cursor = connection.cursor()
    try:
        yield cursor
    finally:
        cursor.close()
        connection.close()


def exhaust_cursor(cursor):
    """Helper method to exhaust all result sets from a cursor to prevent MySQL connection issues"""
    while True:
        if not cursor.nextset():
            break


def validate_preference_values_for_add_and_delete_preference(preference, preference_values):
    if preference == 'genre':
        # Preference values must be length 1
        # Preference values must have a string with the genre in its first value
        if len(preference_values) != 1 or not isinstance(preference_values[0], str):
            return jsonify({
                'success': False,
                'error': 'Preference values must be a list with 1 element: genre_name: str'
            }), 400
    else:
        return jsonify({'success': False, 'error': "Invalid preference type. Must be 'genre'."}), 400
    
    return None


def validate_preference_for_get_preferences(preference):
    if preference not in (None, 'genre', 'date'):
        return jsonify({'success': False, 'error': "Invalid preference type. Must be either 'genre' or 'date'."}), 400
    return None


def validate_preference_values_for_update_preference(preference, preference_values):
    if preference == 'date':
        # Preference values must be length 2
        # Preference values must have NULL or Date strings 'YYYY-MM-DD'
        if len(preference_values) != 2:
            return jsonify({
                'success': False,
                'error': "Preference values must be a list with 2 elements: each as a 'YYYY-MM-DD': str or None"
            }), 400

        start_time, end_time = preference_values[0], preference_values[1]

        try:
            datetime.strptime(start_time, '%Y-%m-%d') if start_time is not None else None
            datetime.strptime(end_time, '%Y-%m-%d') if end_time is not None else None
        except ValueError:
            return jsonify({
                'success': False,
                'error': "Preference values must be a list with 2 elements: each as a 'YYYY-MM-DD': str"
            }), 400

        # Makes sure end_time isn't before start_time, could've been handled in SP
        if start_time and end_time and end_time < start_time:
            return jsonify({
                'success': False,
                'error': "Preference values must have dates start_date and end_date exactly 'YYYY-MM-DD' where end_date isn't before start_date"
            }), 400
    else:
        return jsonify({'success': False, 'error': "Invalid preference type. Must be 'date'."}), 400

    return None


def get_date_range_row_from_cursor(cursor):
    date_range_row = []
    dates = cursor.fetchall()[0] # Get the first result set for date range preferences
    for date in dates:
        if date is not None:
            date = date.strftime('%Y-%m-%d') # Convert date objects to strings in 'YYYY-MM-DD' format
        date_range_row.append(date)
    return date_range_row


def get_genre_rows_from_cursor(cursor):
    genre_rows = []
    for row in cursor.fetchall():
        genre_rows.append(row[0]) # Get the second result set for genre preferences
    return genre_rows


def get_preferences_from_cursor_and_request_data(cursor, user_id, preference):
    if preference is None:
        cursor.execute("CALL sp_user_preferences(%s)", (user_id,))
        date_range_row = get_date_range_row_from_cursor(cursor)
        cursor.nextset()
        genre_rows = get_genre_rows_from_cursor(cursor)
        preferences = {'genre': genre_rows, 'date': date_range_row}

    elif preference == 'genre':
        cursor.execute("CALL sp_user_genre_preferences(%s)", (user_id,))
        genre_rows = get_genre_rows_from_cursor(cursor)
        preferences = {'genre': genre_rows}

    elif preference == 'date':
        cursor.execute("CALL sp_user_date_preferences(%s)", (user_id,))
        date_range_row = get_date_range_row_from_cursor(cursor)
        preferences = {'date': date_range_row}

    return preferences


def initialize_user_preferences_in_db(data):
    try:
        with get_cursor() as cursor:
            cursor.callproc('sp_create_user_preferences', [data['user_id']])
        return jsonify({'success': True}), 200
    except mysql.connector.Error as err:
        return jsonify({'success': False, 'error': str(err)}), 500
    

def add_genre_preference_to_db(data):
    try:
        with get_cursor() as cursor:
            cursor.callproc('sp_create_user_genre_preference', [data['user_id'], data['preference_values'][0]])
        return jsonify({'success': True}), 200
    except mysql.connector.Error as err:
        return jsonify({'success': False, 'error': str(err)}), 500


def get_preferences_from_db(data):
    try:
        with get_cursor() as cursor:
            preferences = get_preferences_from_cursor_and_request_data(cursor, data['user_id'], data.get('preference'))
            exhaust_cursor(cursor) # Ensure all result sets are consumed to prevent MySQL connection issues
        return jsonify({'success': True, 'preferences': preferences}), 200
    except mysql.connector.Error as err:
        return jsonify({'success': False, 'error': str(err)}), 500


def update_date_preference_in_db(data):
    try:
        with get_cursor() as cursor:
            cursor.callproc('sp_update_user_date_preference', [data['user_id'], data['preference_values'][0], data['preference_values'][1]])
        return jsonify({'success': True}), 200
    except mysql.connector.Error as err:
        return jsonify({'success': False, 'error': str(err)}), 500
    

def delete_genre_preference_from_db(data):
    try:
        with get_cursor() as cursor:
            cursor.callproc('sp_delete_user_genre_preference', [data['user_id'], data['preference_values'][0]])
        return jsonify({'success': True}), 200
    except mysql.connector.Error as err:
        return jsonify({'success': False, 'error': str(err)}), 500


if __name__ == '__main__':
    app.run(port=PORT, debug=DEBUG_MODE)