from flask import (
    Blueprint,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from db import get_connection
from utils import role_required, validate_csrf

users_bp = Blueprint("users", __name__)


@users_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")

    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")

    with get_connection() as connection:
        with connection.cursor() as cursor:
            user = cursor.execute(
                """
                SELECT *
                FROM users
                WHERE username = ?
                  AND status = 'ACTIVE'
                """,
                (username,),
            ).fetchone()

    if user is None:
        return "Невалидно потребителско име или парола.", 401

    if not check_password_hash(user["password_hash"], password):
        return "Невалидно потребителско име или парола.", 401

    session.clear()
    session["user_id"] = user["id"]
    session["username"] = user["username"]
    session["role"] = user["role"]

    if user["role"] == "public":
        return redirect(url_for("tours.home"))

    return redirect(url_for("tours.admin_tours"))


@users_bp.route("/logout", methods=["POST"])
def logout():
    validate_csrf()
    session.clear()
    return redirect(url_for("tours.home"))


@users_bp.route("/register", methods=["GET", "POST"])
def register_public():
    if request.method == "GET":
        return render_template("register_public.html")

    username = request.form.get("username", "").strip()
    email = request.form.get("email", "").strip()
    password = request.form.get("password", "")

    if not username or "@" not in email or len(password) < 8:
        return "Проверете регистрационните данни.", 400

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO users
                    (username, email, password_hash, role, status)
                VALUES (?, ?, ?, 'public', 'ACTIVE')
                """,
                (username, email, generate_password_hash(password)),
            )

    return redirect(url_for("users.login"))


@users_bp.route("/operator/register", methods=["GET", "POST"])
def register_operator():
    if request.method == "GET":
        return render_template("register_operator.html")

    validate_csrf()

    username = request.form.get("username", "").strip()
    email = request.form.get("email", "").strip()
    password = request.form.get("password", "")

    if not username or "@" not in email or len(password) < 8:
        return "Проверете регистрационните данни.", 400

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO users
                    (username, email, password_hash, role, status)
                VALUES (?, ?, ?, 'operator', 'PENDING_APPROVAL')
                """,
                (username, email, generate_password_hash(password)),
            )

    return "Регистрацията е получена и очаква одобрение от администратор."


@users_bp.route("/admin/users/<int:user_id>/approve", methods=["POST"])
@role_required("admin")
def approve_operator(user_id):
    validate_csrf()

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE users
                SET status = 'ACTIVE'
                WHERE id = ?
                  AND role = 'operator'
                  AND status = 'PENDING_APPROVAL'
                """,
                (user_id,),
            )

    return redirect(url_for("admin_users"))
