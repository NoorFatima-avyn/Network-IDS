
import logging

from flask import Flask, jsonify, render_template

from config import BACKEND
from database.database import initialize_database
from backend.routes import api
from backend.monitoring import MonitoringManager
from detection.detection_engine import DetectionEngine


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)


def create_app():

    app = Flask(
        __name__,
        template_folder="frontend/templates",
        static_folder="frontend/static"
    )

    initialize_database()

    detection_engine = DetectionEngine()
    manager = MonitoringManager(detection_engine=detection_engine)

    app.extensions["monitoring_manager"] = manager

    app.register_blueprint(api)

    @app.route("/")
    def home():
        return render_template("index.html")

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({
            "error": "Resource not found."
        }), 404

    return app


app = create_app()


if __name__ == "__main__":
    app.run(
        host=BACKEND.get("host", "127.0.0.1"),
        port=BACKEND.get("port", 5000),
        debug=False
    )
