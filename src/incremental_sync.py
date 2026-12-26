
import os
import json
import re
import pymysql
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()

# MySQL Config
host = os.getenv("host")
user = os.getenv("user")
password = os.getenv("password")
database = os.getenv("database")

# MongoDB Config
mongo_client = os.getenv("MONGO_URI")

# Establish Connections
conn = pymysql.connect(
    host=host,
    user=user,
    password=password,
    database=database,
    cursorclass=pymysql.cursors.DictCursor
)
cursor = conn.cursor()

client = MongoClient(mongo_client, serverSelectionTimeoutMS=10000)
client.admin.command("ping")

print("MySQL connection established")
print("MongoDB connection established")

mongo_db = client["moviesdb"]
movies_collection = mongo_db["movies"]
ratings_collection = mongo_db["ratings"]
users_collection = mongo_db["users"]

# Fetch Checkpoint
PIPELINE_NAME = "mysql_mongodb_sync"

def get_checkpoint():
    cursor.execute("""
        SELECT last_processed_id
        FROM sync_checkpoint
        WHERE pipeline_name = %s
    """, (PIPELINE_NAME,))

    result = cursor.fetchone()

    if result is None:
        raise ValueError("Checkpoint not found")

    return result["last_processed_id"]

last_processed_id = get_checkpoint()
print("Last Processed ID:", last_processed_id)

# Fetch Pending Changes
def get_pending_changes(last_processed_id, batch_size=100):
    cursor.execute("""
        SELECT change_id, table_name, operation, old_key, new_key, changed_at
        FROM change_log
        WHERE change_id > %s
        ORDER BY change_id ASC
        LIMIT %s
    """, (last_processed_id, batch_size))

    return cursor.fetchall()

pending_changes = get_pending_changes(last_processed_id)
print("Pending Events:", len(pending_changes))

if not pending_changes:
    print("No pending changes")

else:
    # Identify Affected Movies and Users
    affected_movie_ids = set()
    affected_user_ids = set()

    for change in pending_changes:
        old_key = json.loads(change["old_key"]) if change["old_key"] else {}
        new_key = json.loads(change["new_key"]) if change["new_key"] else {}

        for key in (old_key, new_key):
            if "movieId" in key:
                affected_movie_ids.add(key["movieId"])
            if "userId" in key:
                affected_user_ids.add(key["userId"])

    # Fetch Affected Movies
    def fetch_affected_movies(movie_ids):
        if not movie_ids:
            return []

        placeholders = ", ".join(["%s"] * len(movie_ids))

        cursor.execute(
            f"""
            SELECT *
            FROM movies_details
            WHERE movieId IN ({placeholders})
            """,
            tuple(movie_ids)
        )

        return cursor.fetchall()

    affected_movies = fetch_affected_movies(sorted(affected_movie_ids))
    existing_movie_ids = {movie["movieId"] for movie in affected_movies}
    deleted_movie_ids = affected_movie_ids - existing_movie_ids

    # Fetch Related Movie Data
    def fetch_movie_related_data(movie_ids):
        if not movie_ids:
            return {"links": [], "ratings": [], "tags": []}

        placeholders = ", ".join(["%s"] * len(movie_ids))
        params = tuple(movie_ids)

        cursor.execute(
            f"""
            SELECT *
            FROM links
            WHERE movieId IN ({placeholders})
            """,
            params
        )
        links = cursor.fetchall()

        cursor.execute(
            f"""
            SELECT *
            FROM ratings
            WHERE movieId IN ({placeholders})
            """,
            params
        )
        ratings = cursor.fetchall()

        cursor.execute(
            f"""
            SELECT *
            FROM movie_tags
            WHERE movieId IN ({placeholders})
            """,
            params
        )
        tags = cursor.fetchall()

        return {"links": links, "ratings": ratings, "tags": tags}

    movie_related_data = fetch_movie_related_data(sorted(existing_movie_ids))

    # Build Movie Documents
    def build_movie_document(movie, links, ratings, tags):
        title_match = re.search(r"\((\d{4})\)$", movie["title"])

        if title_match:
            release_year = title_match.group(1)
            title = movie["title"][:title_match.start()].strip()
        else:
            release_year = None
            title = movie["title"].strip()

        genres = [
            genre.strip()
            for genre in movie["genres"].split("|")
            if genre.strip()
        ]

        link_document = None
        if links:
            link_document = {
                "imdbId": links[0]["imdbId"],
                "tmdbId": links[0]["tmdbId"]
            }

        rating_count = len(ratings)
        average_rating = (
            float(sum(row["rating"] for row in ratings) / rating_count)
            if rating_count > 0
            else None
        )

        tag_counts = {}
        for tag in tags:
            tag_name = tag["tag"]
            tag_counts[tag_name] = tag_counts.get(tag_name, 0) + 1

        tag_document = [
            {"tag": tag, "tagCount": count}
            for tag, count in sorted(tag_counts.items())
        ]

        return {
            "movieId": movie["movieId"],
            "title": title,
            "release_year": release_year,
            "genres": genres,
            "links": link_document,
            "averageRating": average_rating,
            "ratingCount": float(rating_count),
            "tags": tag_document
        }

    rebuilt_movies = {}

    for movie in affected_movies:
        movie_id = movie["movieId"]

        links = [
            row for row in movie_related_data["links"]
            if row["movieId"] == movie_id
        ]
        ratings = [
            row for row in movie_related_data["ratings"]
            if row["movieId"] == movie_id
        ]
        tags = [
            row for row in movie_related_data["tags"]
            if row["movieId"] == movie_id
        ]

        rebuilt_movies[movie_id] = build_movie_document(
            movie, links, ratings, tags
        )

    # Synchronize Movies
    def sync_movie_documents(rebuilt_movies, deleted_movie_ids):
        for movie_id, movie_document in rebuilt_movies.items():
            movies_collection.replace_one(
                {"movieId": movie_id},
                movie_document,
                upsert=True
            )
            print(f"Movie {movie_id} synchronized")

        for movie_id in deleted_movie_ids:
            result = movies_collection.delete_one({"movieId": movie_id})
            print(
                f"Movie {movie_id} deleted. "
                f"Deleted count: {result.deleted_count}"
            )

    sync_movie_documents(rebuilt_movies, deleted_movie_ids)

    # Build User Documents
    def build_user_document(user_id):
        cursor.execute("""
            SELECT COUNT(*) AS totalRatings,
                   ROUND(AVG(rating), 2) AS averageRating
            FROM ratings
            WHERE userId = %s
        """, (user_id,))
        rating_stats = cursor.fetchone()

        cursor.execute("""
            SELECT COUNT(*) AS totalTags
            FROM movie_tags
            WHERE userId = %s
        """, (user_id,))
        tag_stats = cursor.fetchone()

        cursor.execute("""
            SELECT movieId, rating, timestamp
            FROM ratings
            WHERE userId = %s
            ORDER BY timestamp DESC
            LIMIT 10
        """, (user_id,))
        recent_ratings = cursor.fetchall()

        cursor.execute("""
            SELECT movieId, tag, tag_time
            FROM movie_tags
            WHERE userId = %s
            ORDER BY tag_time DESC
            LIMIT 10
        """, (user_id,))
        recent_tags = cursor.fetchall()

        return {
            "userId": user_id,
            "stats": {
                "totalRatings": rating_stats["totalRatings"],
                "averageRating": (
                    float(rating_stats["averageRating"])
                    if rating_stats["averageRating"] is not None
                    else None
                ),
                "totalTags": tag_stats["totalTags"]
            },
            "recentRatings": [
                {
                    "movieId": row["movieId"],
                    "rating": float(row["rating"]),
                    "timestamp": row["timestamp"]
                }
                for row in recent_ratings
            ],
            "recentTags": [
                {
                    "movieId": row["movieId"],
                    "tag": row["tag"],
                    "tag_time": row["tag_time"]
                }
                for row in recent_tags
            ]
        }

    rebuilt_users = {}

    for user_id in sorted(affected_user_ids):
        rebuilt_users[user_id] = build_user_document(user_id)

    # Synchronize Users
    def sync_user_documents(rebuilt_users):
        for user_id, user_document in rebuilt_users.items():
            if (
                user_document["stats"]["totalRatings"] == 0
                and user_document["stats"]["totalTags"] == 0
            ):
                result = users_collection.delete_one({"userId": user_id})
                print(
                    f"User {user_id} deleted. "
                    f"Deleted count: {result.deleted_count}"
                )
            else:
                users_collection.replace_one(
                    {"userId": user_id},
                    user_document,
                    upsert=True
                )
                print(f"User {user_id} synchronized")

    # Identify Affected Ratings
    affected_rating_keys = set()

    for change in pending_changes:
        if change["table_name"] == "ratings":
            old_key = json.loads(change["old_key"]) if change["old_key"] else {}
            new_key = json.loads(change["new_key"]) if change["new_key"] else {}

            for key in (old_key, new_key):
                if "userId" in key and "movieId" in key:
                    affected_rating_keys.add((key["userId"], key["movieId"]))

    # Fetch Affected Ratings
    def fetch_affected_ratings(rating_keys):
        affected_ratings = {}

        for user_id, movie_id in rating_keys:
            cursor.execute("""
                SELECT userId, movieId, rating, timestamp
                FROM ratings
                WHERE userId = %s AND movieId = %s
            """, (user_id, movie_id))

            affected_ratings[(user_id, movie_id)] = cursor.fetchone()

        return affected_ratings

    current_ratings = fetch_affected_ratings(affected_rating_keys)

    # Synchronize Ratings
    def sync_rating_documents(current_ratings):
        for (user_id, movie_id), rating in current_ratings.items():
            if rating is None:
                result = ratings_collection.delete_one({
                    "userId": user_id,
                    "movieId": movie_id
                })
                print(
                    f"Rating ({user_id}, {movie_id}) deleted. "
                    f"Deleted count: {result.deleted_count}"
                )
            else:
                rating_document = {
                    "userId": rating["userId"],
                    "movieId": rating["movieId"],
                    "rating": float(rating["rating"]),
                    "timestamp": rating["timestamp"]
                }

                ratings_collection.replace_one(
                    {"userId": user_id, "movieId": movie_id},
                    rating_document,
                    upsert=True
                )
                print(f"Rating ({user_id}, {movie_id}) synchronized")

    sync_user_documents(rebuilt_users)
    sync_rating_documents(current_ratings)

    # Validate Synchronization
    def validate_synchronization():
        errors = []

        for movie_id in affected_movie_ids:
            actual_movie = movies_collection.find_one(
                {"movieId": movie_id},
                {"_id": 0}
            )
            expected_movie = rebuilt_movies.get(movie_id)

            if actual_movie != expected_movie:
                errors.append(f"Movie {movie_id} mismatch")

        for user_id, expected_document in rebuilt_users.items():
            actual_document = users_collection.find_one(
                {"userId": user_id},
                {"_id": 0}
            )

            if (
                expected_document["stats"]["totalRatings"] == 0
                and expected_document["stats"]["totalTags"] == 0
            ):
                if actual_document is not None:
                    errors.append(f"User {user_id} should be deleted")
            elif actual_document != expected_document:
                errors.append(f"User {user_id} mismatch")

        for (user_id, movie_id), expected_rating in current_ratings.items():
            actual_rating = ratings_collection.find_one({
                "userId": user_id,
                "movieId": movie_id
            })

            if expected_rating is None:
                if actual_rating is not None:
                    errors.append(f"Rating ({user_id}, {movie_id}) should be deleted")
            elif actual_rating is None:
                errors.append(f"Rating ({user_id}, {movie_id}) missing")
            elif (
                actual_rating["rating"] != float(expected_rating["rating"])
                or actual_rating["timestamp"] != expected_rating["timestamp"]
            ):
                errors.append(f"Rating ({user_id}, {movie_id}) mismatch")

        if errors:
            print("VALIDATION FAILED")
            for error in errors:
                print(error)
            raise RuntimeError("Synchronization validation failed")

        print("VALIDATION PASSED")

    # Update Checkpoint
    def update_checkpoint(last_processed_id):
        cursor.execute("""
            UPDATE sync_checkpoint
            SET last_processed_id = %s,
                updated_at = CURRENT_TIMESTAMP
            WHERE pipeline_name = %s
        """, (last_processed_id, PIPELINE_NAME))

        conn.commit()
        print(f"Checkpoint updated to: {last_processed_id}")

    validate_synchronization()

    latest_change_id = pending_changes[-1]["change_id"]
    update_checkpoint(latest_change_id)

cursor.close()
conn.close()
client.close()
