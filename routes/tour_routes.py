from flask import Blueprint, abort, redirect, render_template, request, session, url_for

from queries import (
    SELECT_ACTIVE_TOUR_DEPARTURES_WITH_AVAILABLE_BY_TOUR_ID,
    SELECT_ACTIVE_TOURS_BY_ID,
    SELECT_ACTIVE_TOURS_ORDERED_BY_ID,
    SELECT_TOURS_ORDERED_BY_ID,
    TOGGLE_TOUR_ACTIVITY_STATE,
    UPDATE_TOUR_BY_ID,
)
from db import get_connection
from utils import login_required, role_required, validate_csrf

tours_bp = Blueprint("tours", __name__)


@tours_bp.route("/tours/<int:tour_id>")
def tour_detail(tour_id):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            tour = cursor.execute(
                SELECT_ACTIVE_TOURS_BY_ID,
                (tour_id,),
            ).fetchone()

            departures = cursor.execute(
                SELECT_ACTIVE_TOUR_DEPARTURES_WITH_AVAILABLE_BY_TOUR_ID,
                (tour_id,),
            ).fetchall()

    if tour is None:
        return "Офертата не е намерена.", 404

    return render_template("tour_detail.html", tour=tour, departures=departures)


@tours_bp.route("/admin/tours/<int:tour_id>/toggle-activity", methods=["POST"])
@login_required
@role_required("admin", "operator")
def tour_toggle_activity(tour_id):
    validate_csrf()
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                TOGGLE_TOUR_ACTIVITY_STATE,
                (tour_id,),
            )

    return redirect(url_for("tours.admin_tours"))


@tours_bp.route("/admin/tours/<int:tour_id>/edit", methods=["GET", "POST"])
@login_required
@role_required("admin", "operator")
def tour_edit(tour_id):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            tour = cursor.execute(
                "SELECT * FROM tours WHERE id = ?", (tour_id,)
            ).fetchone()

    if tour is None:
        return "Офертата не е намерена.", 404

    if request.method == "GET":
        return render_template("tour_form.html", tour=tour)

    validate_csrf()

    name = request.form.get("name", "").strip()
    location = request.form.get("location", "").strip()
    description = request.form.get("description", "").strip()

    try:
        price = float(request.form.get("price", ""))
        capacity = int(request.form.get("capacity", ""))
    except ValueError:
        return "Проверете цена и капацитет.", 400

    with get_connection() as connection:
        with connection.cursor() as cursor:
            tour = cursor.execute(
                "SELECT * FROM tours WHERE id = ?", (tour_id,)
            ).fetchone()

            if tour is None:
                abort(404)

            if session["role"] == "operator" and tour["operator_id"] != session["user_id"]:
                abort(403)

            cursor.execute(
                UPDATE_TOUR_BY_ID,
                (
                    name,
                    location,
                    description,
                    price,
                    capacity,
                    float(request.form["latitude"])
                    if request.form.get("latitude", "").strip()
                    else None,
                    float(request.form["longitude"])
                    if request.form.get("longitude", "").strip()
                    else None,
                    request.form.get("map_query", "").strip(),
                    request.form.get("image_url", "").strip(),
                    tour_id,
                ),
            )

    return redirect(url_for("tours.admin_tours"))


@tours_bp.route("/admin/tours/new", methods=["GET", "POST"])
@login_required
@role_required("admin", "operator")
def tour_create():
    if request.method == "GET":
        return render_template("tour_form.html", tour=None)

    validate_csrf()

    name = request.form.get("name", "").strip()
    code = request.form.get("code", "").strip()
    location = request.form.get("location", "").strip()
    description = request.form.get("description", "").strip()
    map_query = request.form.get("map_query", "").strip()

    try:
        price = float(request.form.get("price", ""))
        capacity = int(request.form.get("capacity", ""))

        latitude_raw = request.form.get("latitude", "").strip()
        longitude_raw = request.form.get("longitude", "").strip()

        latitude = float(latitude_raw) if latitude_raw else None
        longitude = float(longitude_raw) if longitude_raw else None
    except ValueError:
        return "Проверете цена, капацитет и координати.", 400

    if not code or not name or not location or not description:
        return "Всички основни текстови полета са задължителни.", 400

    if price < 0 or capacity < 1:
        return "Невалидна цена или капацитет.", 400

    operator_id = (
        session["user_id"]
        if session["role"] == "operator"
        else request.form.get("operator_id")
    )

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO tours (
                    operator_id,
                    code, name, location, description,
                    price, capacity,
                    latitude, longitude, map_query,
                    image_url
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    operator_id,
                    code,
                    name,
                    location,
                    description,
                    price,
                    capacity,
                    latitude,
                    longitude,
                    map_query,
                    request.form.get("image_url", "").strip(),
                ),
            )

    return redirect(url_for("tours.admin_tours"))


@tours_bp.route("/admin/tours")
@login_required
@role_required("admin", "operator")
def admin_tours():
    with get_connection() as connection:
        with connection.cursor() as cursor:
            tours = cursor.execute(SELECT_TOURS_ORDERED_BY_ID).fetchall()

    return render_template("admin_tours.html", tours=tours)


@tours_bp.route("/")
def home():
    with get_connection() as connection:
        with connection.cursor() as cursor:
            tours = cursor.execute(SELECT_ACTIVE_TOURS_ORDERED_BY_ID).fetchall()

    return render_template("index.html", tours=tours)
