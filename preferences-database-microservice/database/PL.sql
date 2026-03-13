-- TODO: Create DML and SPs for the preferences database microservice

-- =========================================================
-- R: Retrieves
-- Retrieve user preferences for a given user ID
DROP PROCEDURE IF EXISTS sp_user_preferences;
DELIMITER //
CREATE PROCEDURE sp_user_preferences (
    IN p_user_id varchar(150)
)
BEGIN
    CALL sp_user_date_preferences(p_user_id);
    CALL sp_user_genre_preferences(p_user_id);
END //
DELIMITER ;

-- Retrieve genre preferences for user
DROP PROCEDURE IF EXISTS sp_user_genre_preferences;
DELIMITER //
CREATE PROCEDURE sp_user_genre_preferences (
    IN p_user_id varchar(150)
)
BEGIN
    SELECT
        Genres.genreName AS 'GENRE'
    FROM Users
    INNER JOIN GenrePreferences ON GenrePreferences.userID = Users.userID
    INNER JOIN Genres ON Genres.genreID = GenrePreferences.genreID
    WHERE Users.userID = p_user_id;
END //
DELIMITER ;

-- Retrieve start and end date preferences for user
DROP PROCEDURE IF EXISTS sp_user_date_preferences;
DELIMITER //
CREATE PROCEDURE sp_user_date_preferences (
    IN p_user_id varchar(150)
)
BEGIN
    SELECT
        DateCreatedPreferences.startDate AS 'START DATE',
        DateCreatedPreferences.endDate AS 'END DATE'
    FROM Users
    INNER JOIN DateCreatedPreferences ON DateCreatedPreferences.userID = Users.userID
    WHERE Users.userID = p_user_id;
END //
DELIMITER ;

-- =========================================================
-- C: Creates
-- Create user preferences for a given user ID (calls the genre and date preference creation SPs)
DROP PROCEDURE IF EXISTS sp_create_user_preferences;
DELIMITER //
CREATE PROCEDURE sp_create_user_preferences (
    IN p_user_id varchar(150)
)
BEGIN
    CALL sp_create_user(p_user_id);
    CALL sp_create_user_date_preference(p_user_id, NULL, NULL);
    -- No default genre preferences to create, so we can skip that part
END //
DELIMITER ;

-- Create user from userID
DROP PROCEDURE IF EXISTS sp_create_user;
DELIMITER //
CREATE PROCEDURE sp_create_user (
    IN p_user_id varchar(150)
)
BEGIN
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;

    START TRANSACTION;

    INSERT INTO Users (userID)
    VALUES (p_user_id);

    IF ROW_COUNT() > 0 THEN
        COMMIT;
    ELSE
        ROLLBACK;
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Insert failed, no rows affected';
    END IF;
END //
DELIMITER ;

-- Create Genre Preferences for a user
DROP PROCEDURE IF EXISTS sp_create_user_genre_preference;
DELIMITER //
CREATE PROCEDURE sp_create_user_genre_preference(
    IN p_user_id varchar(150),
    IN p_genre_name varchar(50)
)
BEGIN
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;

    START TRANSACTION;

    -- Check that userID and genreName pair doesn't already exist to prevent duplicates
    IF EXISTS (
        SELECT 1 FROM GenrePreferences
        INNER JOIN Genres ON Genres.genreID = GenrePreferences.genreID
        WHERE GenrePreferences.userID = p_user_id AND Genres.genreName = p_genre_name
    ) THEN
        ROLLBACK;
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Insert failed, duplicate entry';
    END IF;

    INSERT INTO GenrePreferences (userID, genreID)
    VALUES (p_user_id, (SELECT genreID FROM Genres WHERE genreName = p_genre_name));

    IF ROW_COUNT() > 0 THEN
        COMMIT;
    ELSE
        ROLLBACK;
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Insert failed, no rows affected';
    END IF;
END //
DELIMITER ;

-- Create date preferences for a user
DROP PROCEDURE IF EXISTS sp_create_user_date_preference;
DELIMITER //
CREATE PROCEDURE sp_create_user_date_preference(
    IN p_user_id varchar(150),
    IN p_start_date DATE,
    IN p_end_date DATE
)
BEGIN
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;

    START TRANSACTION;

    INSERT INTO DateCreatedPreferences (userID, startDate, endDate)
    VALUES (p_user_id, p_start_date, p_end_date);

    IF ROW_COUNT() > 0 THEN
        COMMIT;
    ELSE
        ROLLBACK;
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Insert failed, no rows affected';
    END IF;
END //
DELIMITER ;

-- =========================================================
-- U: Updates
-- Update date preferences for a user
DROP PROCEDURE IF EXISTS sp_update_user_date_preference;
DELIMITER //
CREATE PROCEDURE sp_update_user_date_preference(
    IN p_user_id varchar(150),
    IN p_start_date DATE,
    IN p_end_date DATE
)
BEGIN
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;

    START TRANSACTION;

    UPDATE DateCreatedPreferences SET
        startDate = p_start_date,
        endDate = p_end_date
    WHERE userID = p_user_id;

    IF ROW_COUNT() > 0 THEN
        COMMIT;
    ELSE
        ROLLBACK;
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Update failed, ID not found or no changes made';
    END IF;
END //
DELIMITER ;

-- =========================================================
-- D: Deletes
-- Delete a genre preference for a user
DROP PROCEDURE IF EXISTS sp_delete_user_genre_preference;
DELIMITER //
CREATE PROCEDURE sp_delete_user_genre_preference(
    IN p_user_id varchar(150), 
    IN p_genre_name varchar(50)
)
BEGIN
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;

    START TRANSACTION;

    DELETE FROM GenrePreferences
    WHERE userID = p_user_id AND genreID = (SELECT genreID FROM Genres WHERE genreName = p_genre_name);

    IF ROW_COUNT() > 0 THEN
        COMMIT;
    ELSE
        ROLLBACK;
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Delete failed, ID not found';
    END IF;
END //
DELIMITER ;