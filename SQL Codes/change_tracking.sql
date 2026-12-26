CREATE TABLE IF NOT EXISTS change_log (
    change_id BIGINT AUTO_INCREMENT PRIMARY KEY, -- UNIQUE SEQ ID FOR EACH CHANGE
    table_name VARCHAR(100) NOT NULL, -- WHICH TABLE CHANGED
    operation VARCHAR(10) NOT NULL, -- TYPE OF OPS
    old_key JSON, -- PREV PRI KEY
    new_key JSON, -- CURR PRI KEY
    changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP -- WHEN CHANGE REC
);

-- CHECKPOINT TABLE
CREATE TABLE IF NOT EXISTS sync_checkpoint (
    pipeline_name VARCHAR(100) PRIMARY KEY,
    last_processed_id BIGINT NOT NULL DEFAULT 0,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

INSERT IGNORE INTO sync_checkpoint (pipeline_name, last_processed_id)
VALUES ('mysql_mongodb_sync', 0);

-- movies_details
CREATE TRIGGER movies_after_insert
AFTER INSERT ON movies_details
FOR EACH ROW
INSERT INTO change_log (table_name, operation, new_key)
VALUES ('movies_details', 'INSERT', JSON_OBJECT('movieId', NEW.movieId));

CREATE TRIGGER movies_after_update
AFTER UPDATE ON movies_details
FOR EACH ROW
INSERT INTO change_log (table_name, operation, old_key, new_key)
VALUES ('movies_details', 'UPDATE', JSON_OBJECT('movieId', OLD.movieId), JSON_OBJECT('movieId', NEW.movieId));

CREATE TRIGGER movies_after_delete
AFTER DELETE ON movies_details
FOR EACH ROW INSERT INTO change_log (table_name, operation, old_key)
VALUES ('movies_details', 'DELETE', JSON_OBJECT('movieId', OLD.movieId));


-- links
CREATE TRIGGER links_after_insert
AFTER INSERT ON links
FOR EACH ROW
INSERT INTO change_log (table_name, operation, new_key)
VALUES ('links', 'INSERT', JSON_OBJECT('movieId', NEW.movieId));

CREATE TRIGGER links_after_update
AFTER UPDATE ON links
FOR EACH ROW
INSERT INTO change_log (table_name, operation, old_key, new_key)
VALUES ('links', 'UPDATE', JSON_OBJECT('movieId', OLD.movieId), JSON_OBJECT('movieId', NEW.movieId));

CREATE TRIGGER links_after_delete
AFTER DELETE ON links
FOR EACH ROW
INSERT INTO change_log (table_name, operation, old_key)
VALUES ('links', 'DELETE', JSON_OBJECT('movieId', OLD.movieId));

-- ratings
CREATE TRIGGER ratings_after_insert
AFTER INSERT ON ratings
FOR EACH ROW
INSERT INTO change_log (table_name, operation, new_key)
VALUES ('ratings', 'INSERT',
        JSON_OBJECT(
            'userId', NEW.userId,
            'movieId', NEW.movieId
        ));

CREATE TRIGGER ratings_after_update
AFTER UPDATE ON ratings
FOR EACH ROW
INSERT INTO change_log (table_name, operation, old_key, new_key)
VALUES ('ratings', 'UPDATE',
        JSON_OBJECT(
            'userId', OLD.userId,
            'movieId', OLD.movieId
        ),
        JSON_OBJECT(
            'userId', NEW.userId,
            'movieId', NEW.movieId
        ));

CREATE TRIGGER ratings_after_delete
AFTER DELETE ON ratings
FOR EACH ROW
INSERT INTO change_log (table_name, operation, old_key)
VALUES ('ratings', 'DELETE',
        JSON_OBJECT(
            'userId', OLD.userId,
            'movieId', OLD.movieId
        ));

-- movie_tags
CREATE TRIGGER tags_after_insert
AFTER INSERT ON movie_tags
FOR EACH ROW
INSERT INTO change_log (table_name, operation, new_key)
VALUES ('movie_tags', 'INSERT',
        JSON_OBJECT(
            'userId', NEW.userId,
            'movieId', NEW.movieId,
            'tag', NEW.tag
        ));

CREATE TRIGGER tags_after_update
AFTER UPDATE ON movie_tags
FOR EACH ROW
INSERT INTO change_log (table_name, operation, old_key, new_key)
VALUES ('movie_tags', 'UPDATE',
        JSON_OBJECT(
            'userId', OLD.userId,
            'movieId', OLD.movieId,
            'tag', OLD.tag
        ),
        JSON_OBJECT(
            'userId', NEW.userId,
            'movieId', NEW.movieId,
            'tag', NEW.tag
        ));

CREATE TRIGGER tags_after_delete
AFTER DELETE ON movie_tags
FOR EACH ROW
INSERT INTO change_log (table_name, operation, old_key)
VALUES ('movie_tags', 'DELETE',
        JSON_OBJECT(
            'userId', OLD.userId,
            'movieId', OLD.movieId,
            'tag', OLD.tag
        ));