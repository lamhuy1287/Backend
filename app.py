from flask import (
    Flask,
    send_from_directory
)

from flask_cors import CORS

from config import Config

from extensions import (
    db,
    migrate,
    jwt,
    socketio
)

from routes import register_routes

import models

import os


def create_app():

    app = Flask(__name__)

    app.config.from_object(Config)

    # =====================
    # UPLOAD FOLDER
    # =====================

    UPLOAD_FOLDER = "uploads"

    app.config["UPLOAD_FOLDER"] = (
        UPLOAD_FOLDER
    )

    os.makedirs(
        UPLOAD_FOLDER,
        exist_ok=True
    )

    # =====================
    # ENABLE CORS (CẬP NHẬT ĐỂ HỖ TRỢ CHATBOT)
    # =====================

    CORS(app, 
         origins=['http://localhost:3000', 'http://localhost:5173', 'http://127.0.0.1:5173'],
         supports_credentials=True,
         allow_headers=['Content-Type', 'Authorization', 'X-Session-ID'],
         methods=['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS'])

    # =====================
    # INIT EXTENSIONS
    # =====================

    db.init_app(app)

    migrate.init_app(app, db)

    jwt.init_app(app)

    socketio.init_app(app)

    # =====================
    # REGISTER ROUTES
    # =====================

    register_routes(app)  # <--- Tất cả routes được đăng ký ở đây

    # =====================
    # KHÔNG CẦN ĐĂNG KÝ CHAT Ở ĐÂY NỮA
    # (Đã được đăng ký trong register_routes)
    # =====================
    
    # =====================
    # PUBLIC IMAGE ROUTE
    # =====================

    @app.route("/uploads/<filename>")
    def uploaded_file(filename):

        return send_from_directory(
            app.config["UPLOAD_FOLDER"],
            filename
        )

    return app