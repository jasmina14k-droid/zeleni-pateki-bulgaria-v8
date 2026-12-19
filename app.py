import os

from flask import Flask

from routes.booking_routes import bookings_bp
from routes.tour_routes import tours_bp
from routes.user_routes import users_bp
from utils import get_csrf_token, init_db, migrate_ownership

app = Flask(__name__)
app.register_blueprint(bookings_bp)
app.register_blueprint(tours_bp)
app.register_blueprint(users_bp)

app.secret_key = os.environ.get("SECRET_KEY")
if not app.secret_key:
    raise RuntimeError("SECRET_KEY environment variable is required.")


@app.context_processor
def inject_csrf_token():
    return {"csrf_token": get_csrf_token}


# init_db()
# migrate_ownership()

if __name__ == "__main__":
    app.run()


# Test comment