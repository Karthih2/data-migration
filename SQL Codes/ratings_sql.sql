CREATE TABLE movies.ratings (
    userId INT,
    movieId INT,
    rating DECIMAL(2,1),
    timestamp BIGINT
);

LOAD DATA LOCAL INFILE 'D:/data-migration/Dataset/ratings.csv'
INTO TABLE movies.ratings
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(userId, movieId, rating, timestamp);