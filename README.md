&#x20;\<img src="[https://img.shields.io/badge/MySQL%20to%20MongoDB-ETL%20%26%20Denormalization%20Migration-4DB33D?style=for-the-badge&logo=mongodb](https://img.shields.io/badge/MySQL%20to%20MongoDB-ETL%20%26%20Denormalization%20Migration-4DB33D?style=for-the-badge\&logo=mongodb)" width="100%">

\<h1 align="center">🔄 MySQL to MongoDB Migration\</h1> \<p align="center">\<b>ETL • Denormalization • Incremental Synchronization • Schema Evolution\</b>\</p>

\<p align="center">   \<img src="[https://img.shields.io/badge/Python-3.10+-blue?logo=python&logoColor=white](https://img.shields.io/badge/Python-3.10+-blue?logo=python\&logoColor=white)">   \<img src="[https://img.shields.io/badge/MySQL-Relational-blue?logo=mysql&logoColor=white](https://img.shields.io/badge/MySQL-Relational-blue?logo=mysql\&logoColor=white)">   \<img src="[https://img.shields.io/badge/MongoDB-Document--Oriented-green?logo=mongodb&logoColor=white](https://img.shields.io/badge/MongoDB-Document--Oriented-green?logo=mongodb\&logoColor=white)">   \<img src="[https://img.shields.io/badge/ETL-Data%20Migration-orange](https://img.shields.io/badge/ETL-Data%20Migration-orange)">   \<img src="[https://img.shields.io/badge/Data%20Modeling-Schema%20Design-critical](https://img.shields.io/badge/Data%20Modeling-Schema%20Design-critical)">   \<img src="[https://img.shields.io/badge/Project-Complete-success](https://img.shields.io/badge/Project-Complete-success)"> \</p>

---

## 📌 Executive Summary

This project migrates a **MovieLens database from MySQL to MongoDB**, containing 9,742 movies, 100,836 ratings and 610 users.

Instead of directly copying relational tables into MongoDB, I redesigned the data model around how the data is accessed. Movie information, links, genres, ratings and tags are transformed into document-oriented structures.

The project goes beyond the initial migration with **incremental synchronization, schema evolution and migration validation**. This allows the system to process database changes, detect newly added columns and verify the migrated data.

---

## 🧭 About the Project

Relational databases organize data into tables, while document databases organize data into flexible documents. Migrating between them requires changes to the data structure and relationships.

This project demonstrates that process using Python, MySQL and MongoDB. It covers data extraction, transformation, document design, indexing, change tracking, schema updates and validation.

---

## ✅ What I Did

### 1. Built the MySQL source database

I loaded the MovieLens CSV files (`Dataset/`) into MySQL using the scripts in `SQL Codes/`.

The source database contains four tables:

| Table            | Purpose                     |
| ---------------- | --------------------------- |
| `movies_details` | Movie information           |
| `links`          | IMDb and TMDb identifiers   |
| `ratings`        | User ratings and timestamps |
| `movie_tags`     | Tags added by users         |

I also created two additional tables for incremental synchronization:

- `change_log`: Stores database changes captured through triggers.
- `sync_checkpoint`: Tracks the last processed change ID.

### 2. Designed the MongoDB data model

I designed the target structure based on how movie and user information needs to be accessed.

The migration produces three collections:

- **`movies`**: Movie details, genres, links, rating statistics and aggregated tags.
- **`ratings`**: Individual user ratings.
- **`users`**: User statistics, recent ratings and recent tags.

The design uses embedded documents and separate collections based on the data structure and access requirements.

### 3. Extracted the data

I connected MySQL using PyMySQL and retrieved the source records.

Movie details and external links were combined during extraction so that the movie documents could contain their corresponding IMDb and TMDb identifiers.

### 4. Transformed the data into documents

The extracted relational data was reshaped into MongoDB documents.

**Movies**

- Extracted release years from movie titles.
- Converted pipe-separated genres into arrays.
- Embedded IMDb and TMDb identifiers inside a `links` object.
- Calculated average ratings and rating counts.
- Grouped movie tags and calculated tag counts.

**Users**

- Grouped ratings and tags by user.
- Calculated total ratings, average rating and total tags.
- Stored the 10 most recent ratings and tags.

**Ratings**

- Stored individual user ratings as separate documents with their associated movie and timestamp information.

Example movie document:

```json
{
  "movieId": 1,
  "title": "Toy Story",
  "genres": ["Adventure", "Animation", "Children", "Comedy", "Fantasy"],
  "release_year": "1995",
  "links": {
    "imdbId": "0114709",
    "tmdbId": 862
  },
  "averageRating": 3.92,
  "ratingCount": 215,
  "tags": [
    {"tag": "fun", "tagCount": 1},
    {"tag": "pixar", "tagCount": 3}
  ]
}
```

### 5. Loaded into MongoDB

I used PyMongo to insert the transformed data into the three MongoDB collections.

The initial migration was implemented in `full-data-migration.ipynb`.

### 6. Added indexes

I created indexes based on the fields used for lookups and filtering.

| Collection | Index                  | Purpose             |
| ---------- | ---------------------- | ------------------- |
| `movies`   | `movieId` (unique)     | Movie lookup        |
| `movies`   | `genres`               | Genre filtering     |
| `movies`   | `title` (text)         | Movie title search  |
| `ratings`  | `userId` + `timestamp` | User rating history |
| `ratings`  | `movieId`              | Movie rating lookup |
| `users`    | `userId` (unique)      | User lookup         |

### 7. Implemented incremental synchronization (V2)

I implemented incremental synchronization in `src/incremental_sync.py` to process changes made to the MySQL source database without repeating the full migration.

- Created MySQL triggers to capture INSERT, UPDATE and DELETE operations across the four source tables.
- Stored changes in `change_log`.
- Used `sync_checkpoint` to track processed changes.
- Identified affected movie and user records.
- Updated or deleted corresponding MongoDB documents.
- Validated synchronization before advancing the checkpoint.

### 8. Implemented schema evolution (V3)

I implemented schema evolution in `src/schema_evolution.py` to detect newly added columns in the MySQL `movies_details` table.

- Used MySQL `information_schema` to detect new columns.
- Added the new `language` column to existing MongoDB movie documents.
- Used bulk updates to synchronize the field.
- Stored synchronized column information in MongoDB metadata.
- Validated the updated documents.

### 9. Implemented migration validation (V4)

I created `src/migration_validation.py` to verify the migrated data.

The validation checks include:

- Movie and rating record count comparison.
- Distinct user count comparison.
- Duplicate ID detection across MongoDB collections.
- Required field validation.
- Validation execution time measurement.

---

## 📊 Results

| Entity         |   MySQL | MongoDB | Status  |
| -------------- | ------: | ------: | ------- |
| Movies         |   9,742 |   9,742 | ✅ Match |
| Ratings        | 100,836 | 100,836 | ✅ Match |
| Distinct Users |     610 |     610 | ✅ Match |

**V4 Validation Results**

| Check                    | Result   |
| ------------------------ | -------- |
| Record count validation  | ✅ Passed |
| User count validation    | ✅ Passed |
| Duplicate ID validation  | ✅ Passed |
| Missing field validation | ✅ Passed |
| Overall validation       | ✅ Passed |

- Total checks: 5
- Passed checks: 5
- Failed checks: 0
- Validation execution time: **1.0181 seconds**

The validation confirms matching record counts, no duplicate IDs and no missing required fields in the checked collections.

---

## 🧠 Design Decisions

- **Embedded vs. separate:** Movie links and aggregated tags are embedded in movie documents. Individual ratings remain in a separate collection.
- **Pre-calculated statistics:** Average ratings, rating counts and user statistics are calculated during transformation to reduce repeated aggregation during reads.
- **Limited user activity:** Only the 10 most recent ratings and tags are stored in each user document.
- **Incremental synchronization:** Change logs and checkpoints allow the system to process source database changes.
- **Schema evolution:** Newly added source columns can be detected and synchronized into existing MongoDB documents.

---

## 🚀 Run It

```bash
git clone https://github.com/Karthih2/data-migration.git
cd data-migration
pip install -r requirements.txt
```

1. Load the MySQL tables using the scripts in `SQL Codes/`.
2. Add MySQL and MongoDB credentials to a `.env` file.
3. Run the initial migration using `full-data-migration.ipynb`.
4. Run incremental synchronization using `py -3.10 src/incremental_sync.py`.
5. Run schema evolution using `py -3.10 src/schema_evolution.py`.
6. Run migration validation using `py -3.10 src/migration_validation.py`.

---

## 🛠️ Tech Stack

\<p align="left">
&#x20; \<img src="[https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white](https://img.shields.io/badge/Python-3776AB?style=flat-square\&logo=python\&logoColor=white)">
&#x20; \<img src="[https://img.shields.io/badge/PyMySQL-4479A1?style=flat-square&logo=mysql&logoColor=white](https://img.shields.io/badge/PyMySQL-4479A1?style=flat-square\&logo=mysql\&logoColor=white)">
&#x20; \<img src="[https://img.shields.io/badge/PyMongo-47A248?style=flat-square&logo=mongodb&logoColor=white](https://img.shields.io/badge/PyMongo-47A248?style=flat-square\&logo=mongodb\&logoColor=white)">
&#x20; \<img src="[https://img.shields.io/badge/Matplotlib-11557C?style=flat-square&logo=matplotlib&logoColor=white](https://img.shields.io/badge/Matplotlib-11557C?style=flat-square\&logo=matplotlib\&logoColor=white)">
&#x20; \<img src="[https://img.shields.io/badge/python--dotenv-ECD53F?style=flat-square&logo=python&logoColor=black](https://img.shields.io/badge/python--dotenv-ECD53F?style=flat-square\&logo=python\&logoColor=black)">
\</p>

---

\<div align="center">

\<h4 align="center">Built with Python, MySQL & MongoDB · ⭐ Star this repo if you found it useful\</h4>

\<img src="[https://capsule-render.vercel.app/api?type=waving&color=0:4479A1,100:4DB33D&height=120&section=footer&animation=twinkling](https://capsule-render.vercel.app/api?type=waving\&color=0:4479A1,100:4DB33D\&height=120\&section=footer\&animation=twinkling)" width="100%"/>

\</div>
