from flask import (
    Blueprint,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from db import get_connection
from utils import (
    get_available_capacity,
    login_required,
    role_required,
    validate_csrf,
)

bookings_bp = Blueprint("bookings", __name__)


@bookings_bp.route("/admin/bookings")
@login_required
@role_required("admin", "operator")
def booking_list():
    tour_id = request.args.get("tour_id", type=int)

    query = """
        SELECT
            b.id,
            b.customer_name,
            b.email,
            b.participants,
            b.status,
            d.departure_date,
            d.capacity,
            t.name AS tour_name,
            t.location,
            t.latitude,
            t.longitude,
            t.map_query
        FROM bookings AS b
        JOIN tour_departures AS d
          ON d.id = b.departure_id
        JOIN tours AS t
          ON t.id = d.tour_id
    """
    parameters = ()

    if tour_id is not None:
        query += " WHERE t.id = ?"
        parameters = (tour_id,)

    query += " ORDER BY b.id DESC"

    with get_connection() as connection:
        with connection.cursor() as cursor:
            rows = cursor.execute(query, parameters).fetchall()

    return render_template("admin_bookings.html", bookings=rows)


@bookings_bp.route("/admin/bookings/<int:booking_id>/confirm", methods=["POST"])
@login_required
@role_required("admin", "operator")
def booking_confirm(booking_id):
    validate_csrf()
    with get_connection() as connection:
        with connection.cursor() as cursor:
            booking = cursor.execute(
                """
                SELECT *
                FROM bookings
                WHERE id = ?
                """,
                (booking_id,),
            ).fetchone()

            if booking is None:
                return "Booking не е намерен.", 404

            if booking["status"] != "PENDING":
                return "Само PENDING booking може да се потвърди.", 400

            available = get_available_capacity(cursor, booking["departure_id"])

            if available is None:
                return "Departure не е намерен.", 400

            if booking["participants"] > available:
                return "Няма достатъчно свободни места.", 400

            cursor.execute(
                """
                UPDATE bookings
                SET status = 'CONFIRMED'
                WHERE id = ?
                """,
                (booking_id,),
            )

    return redirect(url_for("bookings.booking_list"))


@bookings_bp.route("/admin/bookings/<int:booking_id>/cancel", methods=["POST"])
@login_required
@role_required("admin", "operator")
def booking_cancel(booking_id):
    validate_csrf()
    with get_connection() as connection:
        with connection.cursor() as cursor:
            booking = cursor.execute(
                "SELECT * FROM bookings WHERE id = ?", (booking_id,)
            ).fetchone()

            if booking is None:
                return "Booking не е намерен.", 404

            if booking["status"] == "CANCELLED":
                return "Booking вече е отменен.", 400

            cursor.execute(
                """
                UPDATE bookings
                SET status = 'CANCELLED'
                WHERE id = ?
                """,
                (booking_id,),
            )

    return redirect(url_for("bookings.booking_list"))


@bookings_bp.route("/bookings/new", methods=["POST"])
@role_required("public")
def booking_create():
    validate_csrf()

    public_user_id = session["user_id"]

    customer_name = request.form.get("customer_name", "").strip()
    email = request.form.get("email", "").strip()

    try:
        departure_id = int(request.form.get("departure_id", ""))
        participants = int(request.form.get("participants", ""))
    except ValueError:
        return "Невалидни данни.", 400

    if not customer_name or "@" not in email:
        return "Проверете име и e-mail.", 400

    if participants < 1:
        return "Участниците трябва да са поне 1.", 400

    with get_connection() as connection:
        with connection.cursor() as cursor:
            departure = cursor.execute(
                """
                SELECT *
                FROM tour_departures
                WHERE id = ?
                  AND is_active = 1
                """,
                (departure_id,),
            ).fetchone()

            if departure is None:
                return "Заминаването не съществува.", 400

            cursor.execute(
                """
                INSERT INTO bookings (
                    public_user_id,
                    departure_id,
                    customer_name,
                    email,
                    participants,
                    status
                )
                VALUES (?, ?, ?, ?, ?, 'PENDING')
                """,
                (public_user_id, departure_id, customer_name, email, participants),
            )

    return redirect(url_for("bookings.my_bookings"))


@bookings_bp.route("/my-bookings")
@role_required("public")
def my_bookings():
    with get_connection() as connection:
        with connection.cursor() as cursor:
            rows = cursor.execute(
                """
                SELECT
                    b.*,
                    t.name AS tour_name,
                    t.location,
                    t.price,
                    d.departure_date AS preferred_date
                FROM bookings AS b
                JOIN tour_departures AS d ON d.id = b.departure_id
                JOIN tours AS t ON t.id = d.tour_id
                WHERE b.public_user_id = ?
                ORDER BY b.id DESC
                """,
                (session["user_id"],),
            ).fetchall()

    return render_template("my_bookings.html", bookings=rows)
