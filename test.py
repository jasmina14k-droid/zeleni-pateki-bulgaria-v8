import secrets
import sqlite3
from functools import wraps
from hmac import compare_digest
from pathlib import Path

from flask import abort, redirect, request, session, url_for
from werkzeug.security import generate_password_hash

from data import TOURS
from queries import (
    COUNT_ALL_TOUR_DEPARTURES,
    COUNT_ALL_TOURS,
    CREATE_BOOKINGS_TABLE,
    CREATE_DEPARTURES_TABLE,
    CREATE_TOURS_TABLE,
    INSERT_TOUR_DEPARTURES,
    SELECT_TOURS_IDS,
)

DB_PATH = Path("tourism.db")


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db():
    with get_connection() as connection:
        connection.execute(CREATE_TOURS_TABLE)
        connection.execute(CREATE_DEPARTURES_TABLE)
        connection.execute(CREATE_BOOKINGS_TABLE)
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL
                    CHECK(role IN ('public', 'operator', 'admin')),
                status TEXT NOT NULL
                    CHECK(status IN (
                        'ACTIVE',
                        'PENDING_APPROVAL',
                        'DISABLED'
                    )),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        user_count = connection.execute("SELECT COUNT(*) FROM users").fetchone()[0]

        if user_count == 0:
            connection.execute(
                """
                INSERT INTO users
                    (username, email, password_hash, role, status)
                VALUES (?, ?, ?, 'admin', 'ACTIVE')
                """,
                ("admin", "admin@example.com", generate_password_hash("123")),
            )

        admin_id = connection.execute(
            "SELECT id FROM users WHERE username = ?", ("admin",)
        ).fetchone()[0]

        count = connection.execute(COUNT_ALL_TOURS).fetchone()[0]
        if count == 0:
            connection.executemany(
                """
                INSERT INTO tours
                    (operator_id, code, name, location, description,
                        price, capacity,
                        latitude, longitude, map_query,
                        image_url)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [(admin_id, *tour) for tour in TOURS],
            )

        departure_count = connection.execute(COUNT_ALL_TOUR_DEPARTURES).fetchone()[0]

        if departure_count == 0:
            ids = [r[0] for r in connection.execute(SELECT_TOURS_IDS).fetchall()]
            for id_ in ids:
                connection.executemany(
                    INSERT_TOUR_DEPARTURES,
                    [
                        (id_, "2026-11-15", 10),
                        (id_, "2026-11-22", 10),
                    ],
                )


def get_available_capacity(connection, departure_id):
    row = connection.execute(
        """
        SELECT
            d.capacity,
            COALESCE(
                SUM(
                    CASE
                        WHEN b.status = 'CONFIRMED'
                        THEN b.participants
                        ELSE 0
                    END
                ),
                0
            ) AS reserved
        FROM tour_departures AS d
        LEFT JOIN bookings AS b
          ON b.departure_id = d.id
        WHERE d.id = ?
        GROUP BY d.id
        """,
        (departure_id,),
    ).fetchone()

    if row is None:
        return None

    return row["capacity"] - row["reserved"]


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("users.login"))

        return view(*args, **kwargs)

    return wrapped_view


def role_required(*allowed_roles):
    def decorator(view):
        @wraps(view)
        def wrapped_view(*args, **kwargs):
            if "user_id" not in session:
                return redirect(url_for("users.login"))

            if session.get("role") not in allowed_roles:
                abort(403)

            return view(*args, **kwargs)

        return wrapped_view

    return decorator


def migrate_ownership():
    with get_connection() as connection:
        tour_columns = {
            row["name"]
            for row in connection.execute("PRAGMA table_info(tours)").fetchall()
        }

        if "operator_id" not in tour_columns:
            connection.execute("ALTER TABLE tours ADD COLUMN operator_id INTEGER")

        booking_columns = {
            row["name"]
            for row in connection.execute("PRAGMA table_info(bookings)").fetchall()
        }

        if "public_user_id" not in booking_columns:
            connection.execute("ALTER TABLE bookings ADD COLUMN public_user_id INTEGER")


def get_csrf_token():
    token = session.get("csrf_token")

    if token is None:
        token = secrets.token_hex(32)
        session["csrf_token"] = token

    return token


def validate_csrf():
    expected = session.get("csrf_token")
    received = request.form.get("csrf_token", "")

    if not expected or not received or not compare_digest(expected, received):
        abort(400)
