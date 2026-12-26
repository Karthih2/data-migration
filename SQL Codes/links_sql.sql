CREATE TABLE movies.links (
  movieId INT,
  imdbId VARCHAR(15),
  tmdbId INT
);

LOAD DATA LOCAL INFILE 'D:/data-migration/Dataset/links.csv'
INTO TABLE movies.links
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(
  movieId,
  imdbId,
  @tmdbId
)
SET
  tmdbId = NULLIF(TRIM(@tmdbId), '');




