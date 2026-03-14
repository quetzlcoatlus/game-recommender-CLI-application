# Microservice specifications

Implements game recommendation generation feature for the Game-Recommender-CLI project.

## How it works

Microservice that takes a user ID, grabs preferences from preference microservice, sends preference data to game-catalog, and prunes the data that matches based on rules (TODO) for the main program.

## Setting up microservice

You need to define a .env in /game-recommender-microservice

microservice .env example
```
PORT=7005
GAME_CATALOG_PORT=7004
USER_PREFERENCES_PORT=7003
DEBUG_MODE=False
```

### Microservice request format

The endpoints are:
GET request
- HOST/: shows the microservice is running

POST requests
- HOST/get_recommendations: takes a userID, retrieves preferences from preferences microservice and gets a set of games from catalog. Uses set of games to get recommendations into response.

### Microservice request format
```
{
    'user_id': f'{user_id}'
}
```
### Microservice response format

Responds based on how the operation goes

Success Response with reasonable code
```
{
    'recommendations': {
        game_name_1: [metadata],
        game_name_2: [metadata],
        ...
        game_name_n: [metadata]
    }
}
```
Error Response with reasonable code
```
{
    'error': appropriate_message
}
```