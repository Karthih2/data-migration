
import os
import pymysql
from dotenv import load_dotenv
from pymongo import MongoClient
import time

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

start_time = time.perf_counter()

try:
    validation_results = []

    # Record Count Validation
    # MySQL Record Count
    mysql_counts = {}

    tables = {
        "movies_details": "movies",
        "ratings": "ratings",
        "movie_tags": None
    }

    for table, collection in tables.items():
        cursor.execute(f"SELECT COUNT(*) AS total FROM {table}")
        mysql_counts[table] = cursor.fetchone()["total"]

    # MongoDB Rec Counts
    mongo_db = client["moviesdb"]

    mongo_counts = {
        "movies": mongo_db["movies"].count_documents({}),
        "ratings": mongo_db["ratings"].count_documents({}),
        "users": mongo_db["users"].count_documents({})
    }

    print("\nRecord Count Comparison")
    print("MySQL Movies:", mysql_counts["movies_details"])
    print("MongoDB Movies:", mongo_counts["movies"])
    print("MySQL Ratings:", mysql_counts["ratings"])
    print("MongoDB Ratings:", mongo_counts["ratings"])
    print("MySQL Tags:", mysql_counts["movie_tags"])
    print("MongoDB Users:", mongo_counts["users"])

    movie_count_passed = mysql_counts["movies_details"] == mongo_counts["movies"]
    rating_count_passed = mysql_counts["ratings"] == mongo_counts["ratings"]

    validation_results.extend([movie_count_passed, rating_count_passed])

    if movie_count_passed and rating_count_passed:
        print("RECORD COUNT VALIDATION PASSED")
    else:
        print("RECORD COUNT VALIDATION FAILED")

    # User Count Validation
    cursor.execute("""
        SELECT COUNT(DISTINCT userId) AS total_users
        FROM (
            SELECT userId FROM ratings
            UNION
            SELECT userId FROM movie_tags
        ) AS all_users
    """)

    mysql_user_counts = cursor.fetchone()["total_users"]
    mongo_user_count = mongo_db["users"].count_documents({})

    print("\nUser Count Validation")
    print("MySQL Distinct Users:", mysql_user_counts)
    print("MongoDB Users:", mongo_user_count)

    user_count_passed = mysql_user_counts == mongo_user_count
    validation_results.append(user_count_passed)

    if user_count_passed:
        print("USER COUNT VALIDATION PASSED")
    else:
        print("USER COUNT VALIDATION FAILED")

    # Duplicate ID Validation
    duplicate_movies = mongo_db["movies"].count_documents({}) - len(
        mongo_db["movies"].distinct("movieId")
    )

    rating_duplicates = mongo_db["ratings"].aggregate([
        {
            "$group": {
                "_id": {
                    "userId": "$userId",
                    "movieId": "$movieId"
                },
                "count": {"$sum": 1}
            }
        },
        {"$match": {"count": {"$gt": 1}}},
        {"$count": "duplicates"}
    ])

    duplicate_ratings = next(rating_duplicates, {}).get("duplicates", 0)

    duplicate_users = mongo_db["users"].count_documents({}) - len(
        mongo_db["users"].distinct("userId")
    )

    print("\nDuplicate ID Validation")
    print("Duplicate Movies:", duplicate_movies)
    print("Duplicate Ratings:", duplicate_ratings)
    print("Duplicate Users:", duplicate_users)

    duplicate_validation_passed = all(count == 0 for count in [
        duplicate_movies, duplicate_ratings, duplicate_users
    ])

    validation_results.append(duplicate_validation_passed)

    if duplicate_validation_passed:
        print("DUPLICATE ID VALIDATION PASSED")
    else:
        print("DUPLICATE ID VALIDATION FAILED")

    # Missing Field Validation
    required_fields = {
        "movies": ["movieId", "title", "genres"],
        "ratings": ["userId", "movieId", "rating", "timestamp"],
        "users": ["userId", "stats"]
    }

    print("\nMissing Field Validation")
    missing_field_passed = True

    for collection_name, fields in required_fields.items():
        collection = mongo_db[collection_name]

        for field in fields:
            missing_count = collection.count_documents({
                "$or": [
                    {field: {"$exists": False}},
                    {field: None}
                ]
            })

            print(f"{collection_name}.{field} missing: {missing_count}")

            if missing_count > 0:
                missing_field_passed = False

    validation_results.append(missing_field_passed)

    if missing_field_passed:
        print("MISSING FIELD VALIDATION PASSED")
    else:
        print("MISSING FIELD VALIDATION FAILED")

    # Performance Benchmark
    execution_time = time.perf_counter() - start_time

    print("\nPerformance Benchmark")
    print(f"Validation Execution Time: {execution_time:.4f} seconds")

    # Overall Validation Summary
    total_checks = len(validation_results)
    passed_checks = sum(validation_results)
    failed_checks = total_checks - passed_checks

    print("\nOverall Validation Summary")
    print("Total Checks:", total_checks)
    print("Passed Checks:", passed_checks)
    print("Failed Checks:", failed_checks)

    if failed_checks == 0:
        print("OVERALL MIGRATION VALIDATION PASSED")
    else:
        print("OVERALL MIGRATION VALIDATION FAILED")

finally:
    cursor.close()
    conn.close()
    client.close()
