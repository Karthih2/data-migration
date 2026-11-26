<img src="https://img.shields.io/badge/MySQL%20to%20MongoDB-ETL%20%26%20Denormalization%20Migration-4DB33D?style=for-the-badge&logo=mongodb" width="100%">

<h1 align="center">🔄 MySQL to MongoDB Migration</h1>
<p align="center"><b>ETL • Denormalization • Query-Driven Design</b></p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-blue?logo=python&logoColor=white">
  <img src="https://img.shields.io/badge/MySQL-Relational-blue?logo=mysql&logoColor=white">
  <img src="https://img.shields.io/badge/MongoDB-Document--Oriented-green?logo=mongodb&logoColor=white">
  <img src="https://img.shields.io/badge/ETL-Data%20Migration-orange">
  <img src="https://img.shields.io/badge/Data%20Modeling-Schema%20Design-critical">
  <img src="https://img.shields.io/badge/Project-Complete-success">
</p>

---

## 📌 Executive Summary

This project migrates a **MovieLens movie database from MySQL to MongoDB**: 9,742 movies, 100,836 ratings and 610 users.

The goal wasn't just to copy tables into collections. I **redesigned the data model** around how the data is actually read. In MySQL, building a full view of one movie (its links, ratings and tags) takes several JOINs. In MongoDB, it's one document and one query.

The whole pipeline is built in Python. It extracts data from MySQL, reshapes it into documents, loads it into MongoDB, adds indexes and checks that every record made it across. **The result: a 100% match on every entity.**

---

## 🧭 About the Project

Relational databases are built to avoid duplicate data. Document databases are built around how data is read. Moving from one to the other means rethinking the structure, not just converting the format.

This project shows that process from start to finish on real data. It covers deciding what to embed and what to keep separate, pre-calculating values that are expensive to compute every time, and choosing indexes for the queries that actually get run.

---

## ✅ What I Did

### 1. Built the MySQL source database
I loaded the MovieLens CSV files (`Dataset/`) into MySQL using the scripts in `SQL Codes/`. That gave me 4 normalized tables:

| Table | Columns |
|---|---|
| `movies` | `movieId` (PK), `title`, `genres` |
| `links` | `movieId` (FK), `imdbId`, `tmdbId` |
| `ratings` | `userId`, `movieId` (FK), `rating`, `rating_time` |
| `movie_tags` | `userId`, `movieId` (FK), `tag`, `tag_time` |

### 2. Designed the MongoDB data model
Before writing any migration code, I planned the target structure based on the questions the database needs to answer: *"Show me this movie"*, *"Find top-rated movies in a genre"*, *"What has this user been doing recently?"*. Both models are documented in `data_models/`.

That led to 3 collections:
- **`movies`**: everything about a movie in one place
- **`ratings`**: every individual rating, kept as its own collection
- **`users`**: a ready-made summary of each user's activity

### 3. Extracted the data
I connected to MySQL with PyMySQL and pulled every table into Pandas DataFrames. Movies and links were joined during extraction, so each movie arrived with its IMDb and TMDb IDs attached.

### 4. Transformed the data into documents
This is where most of the work happened.

**Movies**
- Pulled the release year out of titles with regex (`"Toy Story (1995)"` → `1995`)
- Split pipe-separated genres into arrays (`"Action|Comedy"` → `["Action", "Comedy"]`), so MongoDB can query them directly
- Nested IMDb/TMDb IDs inside a `links` object
- Calculated each movie's **average rating** and **rating count** from the ratings table and stored them on the movie
- Grouped all tags for each movie and counted how often each tag was used

**Users**
- Grouped all ratings and tags by user
- Calculated each user's total ratings, average rating and total tags
- Kept each user's **10 most recent ratings and tags**, so the document stays small however active the user is

**Ratings**
- Converted rating timestamps into proper dates so they can be sorted and filtered by time

The result is a `movies` document like this:
```json
{
  "movieId": 1,
  "title": "Toy Story",
  "genres": ["Adventure", "Animation", "Children", "Comedy", "Fantasy"],
  "release_year": "1995",
  "links": { "imdbId": "0114709", "tmdbId": 862 },
  "averageRating": 3.92,
  "ratingCount": 215,
  "tags": [{ "tag": "fun", "tagCount": 1 }, { "tag": "pixar", "tagCount": 3 }]
}
```

### 5. Loaded into MongoDB
I inserted all three collections in bulk with PyMongo's `insert_many`.

### 6. Added indexes
Each index matches a real query pattern:

| Collection | Index | Why |
|---|---|---|
| `movies` | `movieId` (unique) | Fast lookup, prevents duplicates |
| `movies` | `genres` | Filter movies by genre |
| `movies` | `title` (text) | Search movies by name |
| `ratings` | `userId` + `rating_time` | A user's ratings, newest first |
| `ratings` | `movieId` | All ratings for a movie |
| `users` | `userId` (unique) | Fast user profile lookup |

### 7. Validated the migration
I compared record counts between MySQL and MongoDB for every entity and plotted the comparison with Matplotlib (`visualizations/`).

---

## 📊 Results

| Entity | MySQL | MongoDB | Status |
|---|---|---|---|
| Movies | 9,742 | 9,742 | ✅ Match |
| Ratings | 100,836 | 100,836 | ✅ Match |
| Users | 610 | 610 | ✅ Match |

**What this means:** no data was lost or duplicated during the migration. Every movie and every rating in MySQL exists in MongoDB. The 610 users match the number of unique users in the MySQL ratings data, so every user who rated a movie has a profile.

The difference is in **how the data is used**. A movie page that needed multiple JOINs in MySQL is now a single document read in MongoDB, with ratings and tags already summarized. The count comparison charts are in `visualizations/`.

---

## 🧠 Design Decisions

- **Embedded vs. separate:** links and tags are small and always shown with the movie, so they're embedded. Ratings are high-volume and change constantly, so they live in their own collection.
- **Pre-calculated stats:** storing `averageRating` and `ratingCount` on the movie makes reads instant. The trade-off is that a new rating also means updating the movie.
- **Capped activity:** user documents hold only the latest 10 ratings and tags, which keeps them well under MongoDB's 16MB document limit.

---

## 🚀 Run It

```bash
git clone https://github.com/Karthih2/data-migration.git
cd data-migration
pip install -r requirements.txt
```

1. Load the MySQL tables using the scripts in `SQL Codes/`
2. Add your MySQL and MongoDB credentials to a `.env` file
3. Run `data-migration.ipynb`

---

## 🛠️ Tech Stack

<p align="left">
  <img src="https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white">
  <img src="https://img.shields.io/badge/PyMySQL-4479A1?style=flat-square&logo=mysql&logoColor=white">
  <img src="https://img.shields.io/badge/PyMongo-47A248?style=flat-square&logo=mongodb&logoColor=white">
  <img src="https://img.shields.io/badge/Pandas-150458?style=flat-square&logo=pandas&logoColor=white">
  <img src="https://img.shields.io/badge/Matplotlib-11557C?style=flat-square&logo=plotly&logoColor=white">
  <img src="https://img.shields.io/badge/python--dotenv-ECD53F?style=flat-square&logo=python&logoColor=black">
</p>

---

<div align="center">

### 👤 Karthick S

<a href="https://github.com/Karthih2">
  <img src="https://img.shields.io/badge/GitHub-Karthih2-181717?style=for-the-badge&logo=github&logoColor=white">
</a>
<a href="https://grouplens.org/datasets/movielens/">
  <img src="https://img.shields.io/badge/Dataset-MovieLens-4DB33D?style=for-the-badge&logo=databricks&logoColor=white">
</a>

<sub>Built with Python, MySQL & MongoDB · ⭐ Star this repo if you found it useful</sub>

</div>
<img src="https://capsule-render.vercel.app/api?type=waving&color=0:4479A1,100:4DB33D&height=120&section=footer&animation=twinkling" width="100%"/>
