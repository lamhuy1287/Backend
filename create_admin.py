# create_admin.py

import bcrypt

from app import create_app
from extensions import db
from models.user import User


def create_admin():

    app = create_app()

    with app.app_context():

        # =========================
        # ADMIN INFO
        # =========================

        name = "Admin"

        email = "admin@gmail.com"

        password = "123456"

        # =========================
        # CHECK EXISTS
        # =========================

        existing_user = User.query.filter_by(
            email=email
        ).first()

        if existing_user:

            print("❌ Admin already exists")

            return

        # =========================
        # HASH PASSWORD
        # =========================

        hashed_password = bcrypt.hashpw(
            password.encode("utf-8"),
            bcrypt.gensalt()
        ).decode("utf-8")

        # =========================
        # CREATE ADMIN
        # =========================

        admin = User(
            name=name,
            email=email,
            password=hashed_password,
            role="admin"
        )

        db.session.add(admin)

        db.session.commit()

        print("✅ Admin created successfully")


if __name__ == "__main__":

    create_admin()