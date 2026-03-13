CALL sp_create_user_preferences(1234);

CALL sp_user_preferences(5678);
CALL sp_user_date_preferences(1234);
CALL sp_user_genre_preferences(1234);

CALL sp_create_user_genre_preference(5678, 'RPG');
CALL sp_delete_user_genre_preference(1234, 'action');

CALL sp_update_user_date_preference(1234, '2020-01-01', NULL);
CALL sp_update_user_date_preference(5678, NULL, '2020-12-31');
CALL sp_update_user_date_preference(1234, NULL, NULL);