CREATE TABLE movies.movies_details (
  movieId INT,
  title VARCHAR(255),
  genres VARCHAR(255)
);

LOAD DATA LOCAL INFILE 'D:/data-migration/Dataset/movies.csv'
INTO TABLE movies.movies_details
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(movieId, title, genres);

