
# services/auth_service.py

import bcrypt

from flask_jwt_extended import (
    create_access_token
)

from extensions import db

from models.user import User

from utils.response import (
    success,
    error
)


class AuthService:

    # =====================================
    # REGISTER
    # =====================================

    @staticmethod
    def register(data):

        name = data.get("username")

        email = data.get("email")

        password = data.get("password")

        # validate
        if not name or not email or not password:

            return error(
                "Missing required fields"
            )

        # check email exists
        existing_user = User.query.filter_by(
            email=email
        ).first()

        if existing_user:

            return error(
                "Email already exists"
            )

        # =================================
        # HASH PASSWORD
        # =================================

        hashed_password = bcrypt.hashpw(
            password.encode("utf-8"),
            bcrypt.gensalt()
        ).decode("utf-8")

        # =================================
        # CREATE USER
        # =================================

        new_user = User(
            name=name,
            email=email,
            password=hashed_password,
            role="user",

            # =====================
            # DEFAULT PROFILE INFO
            # =====================

            phone=None,
            address=None
        )

        db.session.add(new_user)

        db.session.commit()

        return success(
            "Register success",
            {
                "user": {
                    "id": new_user.id,
                    "name": new_user.name,
                    "email": new_user.email,
                    "phone": new_user.phone,
                    "address": new_user.address,
                    "role": new_user.role
                }
            }
        )

    # =====================================
    # LOGIN
    # =====================================

    @staticmethod
    def login(data):

        email = data.get("email")

        password = data.get("password")

        user = User.query.filter_by(
            email=email
        ).first()

        if not user:

            return error(
                "User not found"
            )

        # =================================
        # CHECK PASSWORD
        # =================================

        valid_password = bcrypt.checkpw(
            password.encode("utf-8"),
            user.password.encode("utf-8")
        )

        if not valid_password:

            return error(
                "Wrong password"
            )

        # =================================
        # JWT TOKEN
        # =================================

        access_token = create_access_token(
            identity=str(user.id)
        )

        return success(
            "Login success",
            {
                "access_token": access_token,

                "user": {
                    "id": user.id,
                    "name": user.name,
                    "email": user.email,
                    "phone": user.phone,
                    "address": user.address,
                    "role": user.role
                }
            }
        )

    # =====================================
    # LOGOUT
    # =====================================

    @staticmethod
    def logout():

        return success(
            "Logout success"
        )

