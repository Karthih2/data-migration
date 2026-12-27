
import os
import pymysql
from dotenv import load_dotenv
from pymongo import MongoClient, UpdateOne

load_dotenv()

# MySQL Config
host = os.getenv("host")
user = os.getenv("user")
password = os.getenv("password")
database = os.getenv("database")

# MongoDB Config
mongo_uri = os.getenv("MONGO_URI")

# Establish Connections
conn = pymysql.connect(
    host=host,
    user=user,
    password=password,
    database=database,
    cursorclass=pymysql.cursors.DictCursor
)

cursor = conn.cursor()

client = MongoClient(mongo_uri, serverSelectionTimeoutMS=10000)
client.admin.command("ping")

print("MySQL connection established")
print("MongoDB connection established")

movies_collection = client["moviesdb"]["movies"]
metadata_collection = client["moviesdb"]["schema_sync_metadata"]

try:
    # Step 1: Detect MySQL Columns
    column_query = """
        SELECT COLUMN_NAME
        FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA = %s
        AND TABLE_NAME = %s
    """

    cursor.execute(column_query, (database, "movies_details"))
    source_columns = {row["COLUMN_NAME"] for row in cursor.fetchall()}

    # Columns already handled by V1
    existing_columns = {"movieId", "title", "genres"}

    # Step 2: Read Previously Synchronized Columns
    metadata = metadata_collection.find_one({
        "_id": "movies_details"
    })

    synced_columns = set(
        metadata.get("synced_columns", [])
        if metadata else []
    )

    new_columns = source_columns - existing_columns - synced_columns

    if not new_columns:
        print("No new columns detected. Synchronization skipped.")

    else:
        print("New columns detected:", new_columns)

        # Step 3: Fetch New Column Values
        selected_columns = ["movieId"] + sorted(new_columns)

        select_query = f"""
            SELECT {", ".join(f"`{column}`" for column in selected_columns)}
            FROM movies_details
        """

        cursor.execute(select_query)
        movie_records = cursor.fetchall()

        print("Total records fetched:", len(movie_records))

        # Step 4: Update MongoDB Documents
        operations = []

        for movie in movie_records:
            update_fields = {
                column: movie[column]
                for column in new_columns
            }

            operations.append(
                UpdateOne(
                    {"movieId": movie["movieId"]},
                    {"$set": update_fields}
                )
            )

        result = movies_collection.bulk_write(
            operations,
            ordered=False
        )

        print("MongoDB documents matched:", result.matched_count)
        print("MongoDB documents modified:", result.modified_count)

        # Step 5: Validate Schema Evolution
        validation_passed = (
            result.matched_count == len(movie_records)
        )

        for column in new_columns:
            field_count = movies_collection.count_documents({
                column: {"$exists": True}
            })

            print(f"{column} field count:", field_count)

            if field_count != len(movie_records):
                validation_passed = False

        if validation_passed:
            # Record successful synchronization
            metadata_collection.update_one(
                {"_id": "movies_details"},
                {
                    "$addToSet": {
                        "synced_columns": {
                            "$each": sorted(new_columns)
                        }
                    }
                },
                upsert=True
            )

            print("SCHEMA EVOLUTION VALIDATION PASSED")
        else:
            print("SCHEMA EVOLUTION VALIDATION FAILED")

finally:
    cursor.close()
    conn.close()
    client.close()
