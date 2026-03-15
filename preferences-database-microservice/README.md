-- Active: 1771028527629@@127.0.0.1@3307@user_preferences
# Microservice specifications

Implements CRUD operations for the Game Recommender App connecting to a MySQL Docker container over using Flask.

## How it works

A MySQL container will open on a set port so the microservice knows exactly where to look at localhost. It will save user data persistently in a volume.

So far, the schema for the database looks like this:

![database schema for preferences](image.png)

Given a user ID, the microservice should be able to do CRUD to get all preferences associated with a user so that the Game Recommender service can hand that to the Game Catalog service and prune the results for the user display.

For this project to keep the scope reasonable, there is genre preference and a date created preference. 1 User can be associated with many Genres, and 1 Genre can be associated with many users so this has an intersection table. For date created, there's a range with a start and end date. 1 User can have 1 Date range preference. Either the start or the end date can be NULL in the table as well so either end goes infinitely.

## Setting up microservice

You need to define a .env at the root of /database and /microservice

microservice .env example
```
MYSQL_DATABASE_HOST=localhost
MYSQL_DATABASE_PORT=3307
MYSQL_DATABASE_USER=app_user
MYSQL_DATABASE_PASSWORD=changeMeUser!
MYSQL_DATABASE_DB=user_preferences
```

database .env example
```
# Database settings
MARIADB_VERSION=latest
DB_PORT=3307
MARIADB_ROOT_PASSWORD=changeMeRoot!
MARIADB_DATABASE=user_preferences
MARIADB_USER=app_user
MARIADB_PASSWORD=changeMeUser!

# Volume name (optional to customize)
MARIADB_VOLUME_NAME=mariadb_data
```

Also need to source your own schema in the database to use. I put backup.sql as an example created in MySQLWorkbench. Copy pasted into CLI. Created the stored procedures in PL.sql which I also copy pasted into the CLI.

### Microservice request format

The endpoints are:
GET request
- HOST/: shows the microservice is running

POST requests
- HOST/add_preference: takes a userID and preference data and adds to the database
- HOST/get_preferences: takes a userID and returns preference data associated
- HOST/update_preference: takes a userID and preference data and updates the database
- HOST/delete_preference: takes a userID and preference data and deletes a record in the database

Each POST request should take a JSON with this format in the body:

Set of preference names includes: ['genre', 'date']

'genre' takes one preference value which must match a name in the database, otherwise error.
'date' takes two preference values which must be valid date times or 'null', with the first value being the startDate and the second being the endDate.

### Initialize user
```
{
    'user_id': f'{user_id}'
}
```

### Add preference

Preference must be 'genre'
```
{
    'user_id': f'{user_id}',
    'preference': f'{preference_name}',
    'preference_values': \[f'{value_1}']
}
```

### Get preference
```
{
    'user_id': f'{user_id}',
    'preference': f'{preferenceName}'
}
```

Successful response includes:
```
{
  "preferences": {
    "date": [
      start_date,
      end_date
    ],
    "genre": [
      genre_1,
      ...
      genre_n
    ]
  },
  "success": true
}
```

### Update preference

Preference name must be 'date'
```
{
    'user_id': f'{user_id}',
    'preference': f'{preference_name}',
    'preference_values': \[f'{value_1}', f'{value_2}]
}
```

### Delete preference

Preference name must be 'genre'
```
{
    'user_id': f'{user_id}',
    'preference': f'{preference_name}',
    'preference_values': \[f'{value_1}']
}
```
### Microservice response format

Responds based on how the operation goes

Success Response with reasonable code
```
{
    'success': True
}
```
Error Response with reasonable code
```
{
    'success': False,
    'error_message': appropriate_message
}
```
## Details of CRUD

The microservice will make use of stored procedures on the database to facilitate security and performance.

### Retrieve

Retrieve User Preferences
- Grabs the startDate, endDate associated with User
- Set of all Genres associated with User

Retrieve User Genre Preferences
- Set of all Genres associated with User

Retrieve User Date Preferences
- Grabs the startDate, endDate associated with User

### Create

Genres are hard coded since they're static into a category table

Create initial preferences for user
- Adds date preference to table
- Creates user ID entry in Users table

Create User from userID
- Adds User to Users table with ID set as userID

Create Genre Preference for User
- Adds to intersection table with userID, genreID from genreName. 
- Fails if userID already associated with that genreName.

Create Date Preference for User
- Adds DateCreatedPreference for userID, fields start null, either filled or both filled. 
- Fails if it already exists.

### Update

Update Date Preference for User
- Change either startDate or endDate to null or set dates.

### Delete

Delete Genre Preference for User
- Deletes Genre from intersection table for userID.

## Troubleshooting

docker exec -it mariadb-local mariadb -u app_user -p user_preferences
Prompted to enter password