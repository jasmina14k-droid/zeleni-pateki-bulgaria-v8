CREATE_TOURS_TABLE = """
CREATE TABLE IF NOT EXISTS tours (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    operator_id INTEGER NOT NULL,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    location TEXT NOT NULL,
    description TEXT NOT NULL,
    price REAL NOT NULL CHECK(price >= 0),
    capacity INTEGER NOT NULL CHECK(capacity > 0),

    latitude REAL,
    longitude REAL,
    map_query TEXT,

    image_url TEXT,
    is_active INTEGER NOT NULL DEFAULT 1
        CHECK(is_active IN (0, 1))
)
"""

CREATE_DEPARTURES_TABLE = """
CREATE TABLE IF NOT EXISTS tour_departures (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tour_id INTEGER NOT NULL,
    departure_date TEXT NOT NULL,
    capacity INTEGER NOT NULL CHECK(capacity > 0),
    is_active INTEGER NOT NULL DEFAULT 1
        CHECK(is_active IN (0, 1)),
    FOREIGN KEY (tour_id) REFERENCES tours(id)
)
"""


COUNT_ALL_TOURS = "SELECT COUNT(*) FROM tours"
COUNT_ALL_TOUR_DEPARTURES = "SELECT COUNT(*) FROM tour_departures"

SELECT_ACTIVE_TOURS_ORDERED_BY_ID = """
SELECT *
FROM tours
WHERE is_active = 1
ORDER BY id
"""

SELECT_ACTIVE_TOURS_BY_ID = """
SELECT *
FROM tours
WHERE id = ? AND is_active = 1
"""

SELECT_ACTIVE_TOUR_BY_ID = "SELECT id FROM tours WHERE id = ? AND is_active = 1"

SELECT_TOURS_ORDERED_BY_ID = "SELECT * FROM tours ORDER BY id"

UPDATE_TOUR_BY_ID = """
UPDATE tours
SET name = ?,
    location = ?,
    description = ?,
    price = ?,
    capacity = ?,
    latitude = ?,
    longitude = ?,
    map_query = ?,
    image_url = ?
WHERE id = ?
"""

TOGGLE_TOUR_ACTIVITY_STATE = """
UPDATE tours
SET is_active = CASE WHEN is_active = 1 THEN 0 ELSE 1 END
WHERE id = ?
"""

INSERT_TOUR_DEPARTURES = """
INSERT INTO tour_departures
    (tour_id, departure_date, capacity)
VALUES (?, ?, ?)
"""

SELECT_TOURS_IDS = "SELECT id FROM tours"


SELECT_ACTIVE_TOUR_DEPARTURES_BY_TOUR_ID = """
SELECT *
FROM tour_departures
WHERE tour_id = ?
    AND is_active = 1
ORDER BY departure_date
"""

SELECT_ACTIVE_TOUR_DEPARTURES_WITH_AVAILABLE_BY_TOUR_ID = """
SELECT
    d.id,
    d.departure_date,
    d.capacity,
    d.capacity -
    COALESCE(SUM(
        CASE
            WHEN b.status = 'CONFIRMED'
            THEN b.participants
            ELSE 0
        END
    ), 0) AS available
FROM tour_departures AS d
LEFT JOIN bookings AS b
  ON b.departure_id = d.id
WHERE d.tour_id = ?
  AND d.is_active = 1
GROUP BY d.id
ORDER BY d.departure_date
"""

CREATE_BOOKINGS_TABLE = """
CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    departure_id INTEGER NOT NULL,
    customer_name TEXT NOT NULL,
    email TEXT NOT NULL,
    participants INTEGER NOT NULL CHECK(participants > 0),
    status TEXT NOT NULL DEFAULT 'PENDING'
        CHECK(status IN ('PENDING', 'CONFIRMED', 'CANCELLED')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (departure_id)
        REFERENCES tour_departures(id)
)
"""
