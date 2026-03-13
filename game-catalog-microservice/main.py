import pandas as pd

# Get all possible genres from steamdb.json
def get_genres():
    df = pd.read_json("steamdb.json")
    genres = set()
    # Checks every game in the dataframe and checks their genres, then adds them to the set of genres
    for genre_list in df["genres"]:
        genre_list = genre_list.split(",")
        for genre in genre_list:
            genres.add(genre)
    return list(genres)


if __name__ == "__main__":
    print(get_genres())